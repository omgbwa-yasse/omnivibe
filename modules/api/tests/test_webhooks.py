"""Module 7 — webhooks: signature, filtering, retries, SSRF protection, no redirects, rights, API."""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework.test import APIClient

from modules.api import webhooks as svc
from modules.api.models import Delivery, Webhook
from modules.tasks import permissions as TP
from modules.tasks.services import task as tasks
from omni.core.permissions import PermissionDenied
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder


class Receiver(BaseHTTPRequestHandler):
    calls: list = []
    status = 200

    def do_POST(self):  # noqa: N802
        body = self.rfile.read(int(self.headers["Content-Length"]))
        Receiver.calls.append((dict(self.headers), body))
        self.send_response(Receiver.status)
        if Receiver.status == 302:
            self.send_header("Location", "http://127.0.0.1:1/elsewhere")
        self.end_headers()

    def log_message(self, *args):
        pass


@pytest.fixture
def server():
    Receiver.calls, Receiver.status = [], 200
    httpd = HTTPServer(("127.0.0.1", 0), Receiver)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}/hook"
    httpd.shutdown()


@pytest.fixture
def org(db, settings):
    settings.OMNI_WEBHOOKS_SYNC = True
    settings.OMNI_WEBHOOKS_ALLOW_HTTP = True
    settings.OMNI_WEBHOOKS_ALLOW_PRIVATE = True
    entity, other = EntityFactory(), EntityFactory()
    unit = UnitFactory(entity=entity)
    admin = holder(PositionFactory(unit=unit), svc.PERM, TP.VIEW, TP.ADD)
    clerk = holder(PositionFactory(unit=unit), TP.VIEW, TP.ADD)
    return type("Org", (), dict(entity=entity, other=other, admin=admin, clerk=clerk))


def test_event_is_delivered_signed_and_filtered(org, server, django_capture_on_commit_callbacks):
    hook, secret = svc.create_webhook(actor=org.admin, entity_id=org.entity.pk, name="ERP", url=server,
                                      events=["task.created"])
    svc.create_webhook(actor=org.admin, entity_id=org.entity.pk, name="Only mail", url=server,
                       events=["mail.assigned"])
    with django_capture_on_commit_callbacks(execute=True):
        tasks.create_task(actor=org.clerk, entity_id=org.entity.pk, title="Budget")
    assert len(Receiver.calls) == 1
    headers, body = Receiver.calls[0]
    data = json.loads(body)
    assert data["event"] == "task.created" and data["entity_id"] == org.entity.pk and data["data"]["task_id"]
    expected = hmac.new(secret.encode(), headers["X-Omni-Timestamp"].encode() + b"." + body,
                        hashlib.sha256).hexdigest()
    assert headers["X-Omni-Signature"] == f"sha256={expected}" and headers["X-Omni-Event"] == "task.created"
    d = Delivery.objects.get(webhook=hook)
    assert d.status == "success" and d.response_code == 200 and d.attempts == 1


def test_other_entity_and_inactive_webhooks_receive_nothing(org, server, django_capture_on_commit_callbacks):
    other_admin = holder(PositionFactory(unit=UnitFactory(entity=org.other)), svc.PERM)
    svc.create_webhook(actor=other_admin, entity_id=org.other.pk, name="Other", url=server, events=[])
    hook, _ = svc.create_webhook(actor=org.admin, entity_id=org.entity.pk, name="Off", url=server, events=[])
    svc.update_webhook(actor=org.admin, webhook=hook, is_active=False)
    with django_capture_on_commit_callbacks(execute=True):
        tasks.create_task(actor=org.clerk, entity_id=org.entity.pk, title="x")
    assert Receiver.calls == [] and Delivery.objects.count() == 0


def test_failure_is_retried_with_backoff_then_failed(org, server):
    Receiver.status = 500
    hook, _ = svc.create_webhook(actor=org.admin, entity_id=org.entity.pk, name="ERP", url=server, events=[])
    d = svc.ping(actor=org.admin, webhook=hook)
    assert d.status == "pending" and d.error == "HTTP 500" and d.next_attempt_at > timezone.now()
    assert svc.retry_due() == 0                                       # not due yet
    for _ in range(5):
        Delivery.objects.filter(pk=d.pk).update(next_attempt_at=timezone.now() - dt.timedelta(seconds=1))
        svc.retry_due()
    d.refresh_from_db()
    assert d.status == "failed" and d.attempts == 6 and d.next_attempt_at is None
    Receiver.status = 200
    ok = svc.ping(actor=org.admin, webhook=hook)
    assert ok.status == "success"


def test_redirects_are_not_followed(org, server):
    Receiver.status = 302
    hook, _ = svc.create_webhook(actor=org.admin, entity_id=org.entity.pk, name="R", url=server, events=[])
    d = svc.ping(actor=org.admin, webhook=hook)
    assert d.status == "pending" and d.response_code == 302 and len(Receiver.calls) == 1


def test_ssrf_protection(org, server, settings):
    settings.OMNI_WEBHOOKS_ALLOW_PRIVATE = False
    with pytest.raises(ValueError, match="internal"):
        svc.resolve_public("127.0.0.1", 80)
    with pytest.raises(ValueError, match="internal"):
        svc.resolve_public("10.0.0.5", 80)
    with pytest.raises(ValueError, match="internal"):
        svc.resolve_public("169.254.169.254", 80)                       # cloud metadata
    hook, _ = svc.create_webhook(actor=org.admin, entity_id=org.entity.pk, name="Local", url=server, events=[])
    d = svc.ping(actor=org.admin, webhook=hook)
    assert d.status == "pending" and "internal address refused" in d.error and Receiver.calls == []
    settings.OMNI_WEBHOOKS_ALLOW_HTTP = False
    for url in ("http://example.org/x", "ftp://example.org", "https://user:pw@example.org/x"):
        with pytest.raises(ValidationError):
            svc.check_url(url)
    svc.check_url("https://example.org/x")


def test_rules_and_rights(org, server):
    with pytest.raises(PermissionDenied):
        svc.create_webhook(actor=org.clerk, entity_id=org.entity.pk, name="x", url=server, events=[])
    with pytest.raises(ValidationError):
        svc.create_webhook(actor=org.admin, entity_id=org.entity.pk, name="x", url=server, events=["nope.event"])
    with pytest.raises(ValidationError):
        svc.create_webhook(actor=org.admin, entity_id=org.entity.pk, name=" ", url=server, events=[])
    hook, first = svc.create_webhook(actor=org.admin, entity_id=org.entity.pk, name="x", url=server, events=[])
    assert first not in hook.secret_encrypted
    second = svc.rotate_secret(actor=org.admin, webhook=hook)
    assert second != first and svc.secret_of(hook) == second


def test_api(org, server):
    c = APIClient()
    c.force_authenticate(org.admin)
    e = org.entity.pk
    r = c.post("/api/v1/webhooks", {"entity": e, "name": "ERP", "url": server, "events": ["task.created"]},
               format="json")
    assert r.status_code == 201 and len(r.json()["secret"]) > 30
    hid = r.json()["id"]
    listed = c.get(f"/api/v1/webhooks?entity={e}").json()
    assert listed[0]["name"] == "ERP" and "secret" not in listed[0]
    assert c.post(f"/api/v1/webhooks/{hid}/ping").json()["status"] == "success"
    assert c.get(f"/api/v1/webhooks/{hid}/deliveries").json()[0]["event"] == "webhook.ping"
    assert c.patch(f"/api/v1/webhooks/{hid}", {"is_active": False}, format="json").json()["is_active"] is False
    assert "secret" in c.post(f"/api/v1/webhooks/{hid}/rotate").json()
    assert any(x["event"] == "task.created" for x in c.get("/api/v1/webhooks/events").json())
    clerk = APIClient()
    clerk.force_authenticate(org.clerk)
    assert clerk.get(f"/api/v1/webhooks?entity={e}").status_code == 403
    assert clerk.post(f"/api/v1/webhooks/{hid}/ping").status_code == 403
    assert Webhook.objects.count() == 1
