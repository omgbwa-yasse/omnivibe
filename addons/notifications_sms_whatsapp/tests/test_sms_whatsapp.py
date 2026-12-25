"""Add-on notifications_sms_whatsapp: copy of notifications, numbers, providers, outbox, retries, API."""
from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError
from rest_framework.test import APIClient

from addons.notifications_sms_whatsapp import providers
from addons.notifications_sms_whatsapp import services as sms
from addons.notifications_sms_whatsapp.models import OutboundMessage
from modules.notifications.tests.test_notifications import org, publish  # noqa: F401 — fixture
from omni.core import settings as st

pytestmark = pytest.mark.django_db


def choose(user, channel, phone):
    st.set_setting(sms.NAME, "channel", channel, actor=user, level="user", target_id=user.pk)
    st.set_setting(sms.NAME, "phone", phone, actor=user, level="user", target_id=user.pk)


def assign(o, capture):
    with capture(execute=True):
        publish("mail.assigned", mail_id="m1", number="IN-1", entity_id=o.entity.pk, status="assigned",
                assigned_unit_id=o.unit.pk, actor_id=None)


def test_notification_copied_only_to_users_who_chose_a_channel(org, django_capture_on_commit_callbacks):  # noqa: F811
    choose(org.agent, "whatsapp", "699 11 22 33")
    assign(org, django_capture_on_commit_callbacks)
    msgs = list(OutboundMessage.objects.all())
    assert len(msgs) == 1                                   # head chose nothing
    m = msgs[0]
    assert (m.recipient, m.channel, m.phone, m.status, m.provider) == (org.agent, "whatsapp", "+237699112233",
                                                                        "sent", "demo")
    assert "/mail/m1" in m.body and m.notification is not None and m.provider_ref.startswith("DEMO-")


def test_normalize():
    e = 1
    assert sms.normalize("+33 6 12 34 56 78", e) == "+33612345678"
    assert sms.normalize("00237-650.00.00.00", e) == "+237650000000"
    assert sms.normalize("237650000000", e) == "+237650000000"
    with pytest.raises(ValidationError):
        sms.normalize("12", e)


def test_missing_keys_fail_then_retry(org, monkeypatch):  # noqa: F811
    st.set_setting(sms.NAME, "provider", "twilio", actor=org.root, target_id=org.entity.pk)
    monkeypatch.delenv("OMNI_TWILIO_SID", raising=False)
    m = sms.send(entity_id=org.entity.pk, phone="650000000", body="Bonjour")
    assert m.status == "failed" and "OMNI_TWILIO_SID" in m.error and m.attempts == 1
    monkeypatch.setattr(providers.Twilio, "send", lambda self, c, p, b: "SM123")
    assert sms.retry_failed() == 1
    m.refresh_from_db()
    assert (m.status, m.provider_ref, m.attempts) == ("sent", "SM123", 2)


def test_provider_that_cannot_do_whatsapp(org):  # noqa: F811
    st.set_setting(sms.NAME, "provider", "africastalking", actor=org.root, target_id=org.entity.pk)
    m = sms.send(entity_id=org.entity.pk, phone="650000000", body="x", channel="whatsapp")
    assert m.status == "failed" and "whatsapp" in m.error


def test_api_sees_only_my_messages_and_test_send(org):  # noqa: F811
    sms.send(entity_id=org.entity.pk, phone="650000000", body="à quelqu'un d'autre", recipient=org.head)
    c = APIClient()
    c.force_authenticate(org.agent)
    r = c.post("/api/v1/notifications_sms_whatsapp/test", {"entity": org.entity.pk}, format="json")
    assert r.status_code == 400                             # no number yet
    choose(org.agent, "sms", "650 00 00 01")
    r = c.post("/api/v1/notifications_sms_whatsapp/test", {"entity": org.entity.pk}, format="json")
    assert r.status_code == 201
    rows = c.get(f"/api/v1/notifications_sms_whatsapp/messages?entity={org.entity.pk}&all=1").json()["results"]
    assert [r["phone"] for r in rows] == ["+237650000001"]  # not an admin: only mine


def test_my_preferences(org):  # noqa: F811
    c = APIClient()
    c.force_authenticate(org.agent)
    url = "/api/v1/notifications_sms_whatsapp/preferences"
    assert c.post(url, {"entity": org.entity.pk, "channel": "sms"}, format="json").status_code == 400
    r = c.post(url, {"entity": org.entity.pk, "channel": "sms", "phone": "6 99 00 00 00"}, format="json")
    assert r.json() == {"channel": "sms", "phone": "+237699000000"}
    assert sms.conf("channel", org.entity.pk, org.agent) == "sms"
    assert sms.conf("channel", org.entity.pk, org.head) == "none"
