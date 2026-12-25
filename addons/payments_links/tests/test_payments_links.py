"""Add-on payments_links: RG01–RG04."""
import pytest
from django.core import mail
from django.core.exceptions import ValidationError

from addons.notifications_sms_whatsapp.models import OutboundMessage
from addons.payments_links import services as s
from addons.payments_links.models import LinkSending
from modules.payments.tests.test_payments import (
    pay,
    w,  # noqa: F401 — fixture
)
from omni.core.permissions import PermissionDenied
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


@pytest.fixture
def p(w):  # noqa: F811
    w.client.phone, w.client.email = "699001122", "ngono@exemple.cm"
    w.client.save()
    return pay(w, amount="15000", method="mobile_money", label="Loyer janvier")


def test_rg01_rg02_sms_to_the_contact_with_the_link(w, p):  # noqa: F811
    row = s.send(actor=w.manager, payment=p, channel="sms")
    assert row.status == "sent" and row.to.endswith("699001122")
    msg = OutboundMessage.objects.get(source="payments")
    assert "15 000 XAF" in msg.body and "Loyer janvier" in msg.body and "/payer/" in msg.body
    s.send(actor=w.manager, payment=p, channel="sms")
    links = {OutboundMessage.objects.order_by("pk")[i].body.split("/payer/")[1] for i in range(2)}
    assert len(links) == 1                                                           # the live link is reused


def test_email_typed_address_and_daily_limit(w, p, settings):  # noqa: F811
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    s.send(actor=w.manager, payment=p, channel="email", to="autre@exemple.cm")
    assert mail.outbox[0].to == ["autre@exemple.cm"] and "/payer/" in mail.outbox[0].body
    s.send(actor=w.manager, payment=p, channel="email")
    s.send(actor=w.manager, payment=p, channel="whatsapp")
    with pytest.raises(ValidationError):                                             # RG03: 3 a day
        s.send(actor=w.manager, payment=p, channel="sms")
    assert LinkSending.objects.count() == 3


def test_rules_rights_and_api(w, p):  # noqa: F811
    with pytest.raises(ValidationError):
        s.send(actor=w.manager, payment=p, channel="fax")
    with pytest.raises(PermissionDenied):
        s.send(actor=w.nobody, payment=p, channel="sms")
    p.status = "cancelled"
    p.save(update_fields=["status"])
    with pytest.raises(ValidationError):                                             # RG01: pending only
        s.send(actor=w.manager, payment=p, channel="sms")
    p2 = pay(w, amount="5000", method="mobile_money")
    api = client(w.manager)
    data = api.get(f"/api/v1/payments_links/payments/{p2.pk}/send").json()
    assert data["to"]["email"] == "ngono@exemple.cm" and data["channel"] == "sms"
    r = api.post(f"/api/v1/payments_links/payments/{p2.pk}/send", {"channel": "sms"}, format="json")
    assert r.status_code == 200 and r.json()["status"] == "sent"
    assert client(w.outsider).get(f"/api/v1/payments_links/payments/{p2.pk}/send").status_code == 404
