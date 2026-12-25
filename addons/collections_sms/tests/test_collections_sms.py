"""Add-on collections_sms: RG01–RG03."""
import datetime as dt
from decimal import Decimal

import pytest

from addons.collections_sms import services as s
from addons.collections_sms.models import SmsReminder
from addons.notifications_sms_whatsapp.models import OutboundMessage
from modules.collections import services as svc
from modules.collections.models import Case, Reminder
from modules.collections.tests.conftest import c  # noqa: F401 — fixture
from modules.contacts.models import Contact
from modules.payments.defaults import install as install_payments
from modules.payments.models import Payment
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db
TODAY = dt.date(2026, 6, 30)


def sms_reminder(c, name="Boulangerie Akwa", phone="699001122"):  # noqa: F811
    ct = Contact.objects.create(entity=c.entity, name=name, phone=phone)
    c.invoice(str(ct.pk), name, "250000", dt.date(2026, 3, 1), dt.date(2026, 3, 31))
    svc.run(actor=c.boss, entity_id=c.entity.id, on=TODAY)
    case = Case.objects.get(entity=c.entity, partner_ref=str(ct.pk))
    return ct, Reminder.objects.create(entity=c.entity, case=case, level=9, channel="sms", date=TODAY,
                                       amount=Decimal("250000"), subject="Rappel",
                                       body=f"Bonjour {name}, votre solde de 250 000 XAF est échu.")


def test_rg01_rg02_sms_with_payment_link(c, django_capture_on_commit_callbacks):  # noqa: F811
    install_payments(c.entity)
    ct, r = sms_reminder(c)
    with django_capture_on_commit_callbacks(execute=True):
        svc.send_reminder(actor=c.boss, reminder=r)
    row = SmsReminder.objects.get(reminder=r)
    assert row.state == "sent" and row.phone.endswith("699001122") and "/payer/" in row.body
    p = Payment.objects.get(pk=row.payment_id)
    assert p.amount == Decimal("250000") and p.status == "pending" and p.party_id == ct.pk
    assert OutboundMessage.objects.get(pk=row.message_id).source == "collections"
    assert s.deliver(r).attempts == 1 and OutboundMessage.objects.count() == 1          # RG03: once


def test_rg03_no_phone_then_retry(c, django_capture_on_commit_callbacks):  # noqa: F811
    ct, r = sms_reminder(c, phone="")
    with django_capture_on_commit_callbacks(execute=True):
        svc.send_reminder(actor=c.boss, reminder=r)
    assert SmsReminder.objects.get(reminder=r).state == "no_phone"
    ct.phone = "677112233"
    ct.save()
    assert s.retry_failed() == 1
    row = SmsReminder.objects.get(reminder=r)
    assert row.state == "sent" and "/payer/" in row.body


def test_email_reminders_ignored_and_api(c, django_capture_on_commit_callbacks):  # noqa: F811
    _ct, r = sms_reminder(c)
    with django_capture_on_commit_callbacks(execute=True):
        svc.send_reminder(actor=c.boss, reminder=r)
    assert SmsReminder.objects.count() == 1
    data = client(c.collector).get(f"/api/v1/collections_sms/messages?entity={c.entity.id}").json()
    assert data["items"][0]["state"] == "sent" and data["failed"] == 0
    assert client(c.outsider).get(f"/api/v1/collections_sms/messages?entity={c.entity.id}").status_code == 403
