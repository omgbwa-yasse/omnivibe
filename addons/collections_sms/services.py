"""Add-on collections_sms — RG01 a collection reminder of channel SMS really leaves by SMS or WhatsApp (P01) to the
customer's phone in Contacts; RG02 with Mobile money payments installed (P02), it carries a payment link for the
overdue amount; RG03 one sending per reminder, a failure (no phone, provider down) is kept and retried."""
from __future__ import annotations

import logging

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction

from modules.collections.models import Reminder
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

from .models import SmsReminder

NAME = "collections_sms"
logger = logging.getLogger("omni.collections_sms")


def contact_of(reminder: Reminder):
    """The customer in Contacts: partner reference = contact id, else same name (as module 126 does for emails)."""
    from modules.contacts.models import Contact
    from modules.contacts.models.contact import normalize_name

    case = reminder.case
    qs = Contact.objects.filter(entity_id=reminder.entity_id, archived_at__isnull=True)
    c = qs.filter(pk=case.partner_ref).first() if str(case.partner_ref).isdigit() else None
    if c is None and case.partner_name:
        c = (qs.filter(normalized_name=normalize_name(case.partner_name)).first()
             or qs.filter(name__iexact=case.partner_name.strip()).first())
    return c


def _robot(entity_id: int):
    """Technical account that asks for the payment (the reminder run is nightly, without a user)."""
    from omni.core.models import Grant

    user, created = get_user_model().objects.get_or_create(username="robot-collections-sms", defaults={
        "first_name": "Relances", "last_name": "SMS"})
    if created:
        user.set_unusable_password()
        user.save()
    for perm in ("payments.add_payment",):
        Grant.objects.get_or_create(user=user, entity_id=entity_id, permission=perm)
    return user


def payment_link(row: SmsReminder, contact) -> str:
    """RG02 — a pending mobile money payment for the overdue amount, and its public link (reused on retry)."""
    eid = row.entity_id
    if not (get_setting(NAME, "payment_link", entity=eid) and is_enabled("payments_mobile_money", eid)):
        return ""
    from addons.payments_mobile_money import services as mm
    from modules.payments import services as pay
    from modules.payments.models import Payment, PaymentMethod

    if not PaymentMethod.objects.filter(entity_id=eid, code="mobile_money").exists():
        return ""
    p = Payment.objects.filter(pk=row.payment_id).first() if row.payment_id else None
    if p is None or p.status != "pending":
        r = row.reminder
        p = pay.request_payment(entity_id=eid, amount=r.amount, method_code="mobile_money", actor=_robot(eid),
                                source="collections", source_ref=str(r.case_id),
                                party_id=contact.pk if contact else None,
                                label=f"Relance {r.case.partner_name}"[:255])
        row.payment_id = str(p.pk)
    return mm.web_url(mm.link_for_customer(p))


def text(reminder: Reminder, link: str, limit: int) -> str:
    body = " ".join(f"{reminder.subject}. {reminder.body}".split())
    tail = f" Payer : {link}" if link else ""
    room = limit - len(tail)
    if len(body) > room:
        body = body[: max(0, room - 1)].rstrip() + "…"
    return body + tail


def deliver(reminder: Reminder) -> SmsReminder:
    """RG01–RG03 — idempotent: a reminder already sent is not sent again."""
    from addons.notifications_sms_whatsapp import services as sms

    eid = reminder.entity_id
    with transaction.atomic():
        row, _ = SmsReminder.objects.select_for_update().get_or_create(entity_id=eid, reminder=reminder)
        if row.state == SmsReminder.State.SENT:
            return row
        row.attempts += 1
        contact = contact_of(reminder)
        phone = (contact.phone if contact else "") or ""
        if not phone:
            row.state, row.error = SmsReminder.State.NO_PHONE, "Aucun numéro de téléphone pour ce client."
            row.save()
            return row
        row.channel = str(get_setting(NAME, "channel", entity=eid) or "sms")
        try:
            row.link = payment_link(row, contact)
        except (ValidationError, Exception) as e:  # noqa: BLE001 — no link is better than no reminder
            logger.warning("collections_sms link for reminder %s: %s", reminder.pk, e)
            row.link = ""
        row.body = text(reminder, row.link, int(get_setting(NAME, "max_length", entity=eid) or 320))
        msg = sms.send(entity_id=eid, phone=phone, body=row.body, channel=row.channel, source="collections")
        row.phone, row.message_id = msg.phone, msg.pk
        row.state = SmsReminder.State.SENT if msg.status == "sent" else SmsReminder.State.FAILED
        row.error = "" if msg.status == "sent" else msg.error[:255]
        row.save()
    return row


def on_reminder_sent(event: str, payload: dict) -> None:
    eid = payload.get("entity_id")
    if payload.get("channel") != "sms" or not is_enabled(NAME, eid):
        return
    r = Reminder.objects.filter(pk=payload.get("reminder_id"), entity_id=eid).select_related("case").first()
    if r is not None:
        deliver(r)


def retry_failed(entity_id: int | None = None) -> int:
    qs = SmsReminder.objects.exclude(state=SmsReminder.State.SENT).filter(attempts__lt=5)
    if entity_id:
        qs = qs.filter(entity_id=entity_id)
    return sum(1 for row in qs.select_related("reminder") if deliver(row.reminder).state == SmsReminder.State.SENT)
