"""Workflow connectors: inbound hook (signature, size, circuit, event for triggers), outbound action (conditions,
template, demo, real send through module 7's safe sender, retries), rights."""
from __future__ import annotations

import hashlib
import hmac
import json
from unittest import mock

import pytest
from django.core.exceptions import ValidationError
from django.test import Client

from addons.workflows_connectors import services as s
from addons.workflows_connectors.models import InboundCall, OutboundRun
from modules.workflows.models import Trigger, TriggerRun, WorkflowInstance
from modules.workflows.tests.test_workflows import circuit, setp, w  # noqa: F401
from omni.core.settings import set_setting
from omni.events import bus
from omni.testing import UserFactory

pytestmark = pytest.mark.django_db


def post(hook, body: dict, secret=""):
    raw = json.dumps(body).encode()
    headers = {}
    if secret:
        headers["HTTP_X_OMNI_SIGNATURE"] = "sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    return Client().post(f"/api/v1/workflows_connectors/in/{hook.token}", raw, content_type="application/json",
                         **headers)


def test_inbound_starts_a_circuit_and_feeds_the_triggers(w, django_capture_on_commit_callbacks):  # noqa: F811
    d = circuit(w, code="lead")
    hook = s.save_hook(w.manager, w.a.pk, {"code": "site-web", "name": "Formulaire du site", "start_code": "lead",
                                           "secret": "s3"})
    Trigger.objects.create(entity=w.a, name="Tâche sur demande web", event=s.EVENT, action="notify",
                           conditions=[{"field": "hook", "op": "eq", "value": "site-web"}], config={"message": "{email}"})  # noqa: E501
    assert post(hook, {"subject": "Devis"}).status_code == 400                 # not signed
    with django_capture_on_commit_callbacks(execute=True):
        r = post(hook, {"subject": "Demande de devis", "contact": {"email": "a@example.org"}}, secret="s3")
    assert r.status_code == 200
    i = WorkflowInstance.objects.get(definition=d)
    assert i.subject == "Demande de devis" and i.data["contact.email"] == "a@example.org"
    run = TriggerRun.objects.get()
    assert run.status == "done"
    assert InboundCall.objects.filter(status="refused").count() == 1
    assert Client().post("/api/v1/workflows_connectors/in/00000000-0000-0000-0000-000000000000", b"{}",
                         content_type="application/json").status_code == 404


def test_outbound_conditions_template_demo_then_real(w, django_capture_on_commit_callbacks):  # noqa: F811
    a = s.save_action(w.manager, w.a.pk, {"name": "Alerte Slack", "event": s.EVENT, "preset": "slack",
                                          "url": "https://hooks.slack.com/services/T/B/x",
                                          "template": "Nouvelle demande : {subject} ({hook})",
                                          "conditions": json.dumps([{"field": "hook", "op": "eq", "value": "crm"}])})
    assert "hooks.slack.com" not in a.url and a.host == "hooks.slack.com"
    with django_capture_on_commit_callbacks(execute=True):
        bus.publish(s.EVENT, {"entity_id": w.a.pk, "id": "x1", "hook": "other", "subject": "Non"})
        bus.publish(s.EVENT, {"entity_id": w.a.pk, "id": "x2", "hook": "crm", "subject": "Oui \"vite\""})
    run = OutboundRun.objects.get()
    assert run.status == "simulated" and json.loads(run.body) == {"text": 'Nouvelle demande : Oui "vite" (crm)'}
    set_setting("workflows_connectors", "provider", "http", actor=UserFactory(is_superuser=True), target_id=w.a.pk)
    with mock.patch("addons.workflows_connectors.services.safe.post", return_value=500):
        r = s.test_action(w.manager, w.a.pk, a.pk)
    assert r.status == "pending" and r.next_try_at and r.error == "HTTP 500"
    with mock.patch("addons.workflows_connectors.services.safe.post", return_value=200) as sent:
        r = s.deliver(r)
    assert r.status == "done" and sent.call_args.args[0] == "https://hooks.slack.com/services/T/B/x"


def test_json_template_must_stay_valid_and_rights(w):  # noqa: F811
    with pytest.raises(ValidationError):
        s.save_action(w.manager, w.a.pk, {"name": "API", "event": s.EVENT, "preset": "json",
                                          "url": "https://api.example.org/x", "template": '{"a": {subject}'})
    a = s.save_action(w.manager, w.a.pk, {"name": "API", "event": "workflows.*", "preset": "json",
                                          "url": "https://api.example.org/x", "template": '{"n": "{number}"}'})
    assert json.loads(s.body_of(a, {"number": 'A"1'})) == {"n": 'A"1'}
    with pytest.raises(ValidationError):
        s.save_action(w.manager, w.a.pk, {"name": "x", "event": s.EVENT, "url": "http://10.0.0.1/x", "template": "t"})
    assert w.api_nobody.post("/api/v1/workflows_connectors/hooks", {"entity": w.a.pk, "code": "zz"},
                             format="json").status_code == 403
    assert w.api.get(f"/api/v1/workflows_connectors/overview?entity={w.a.pk}").status_code == 200
