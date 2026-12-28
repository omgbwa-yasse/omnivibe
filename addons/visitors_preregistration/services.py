"""Visitor preregistration.

RG01 — the host announces a visitor: a known contact, or a name (the contact is created at arrival, kind person,
       reusing an existing contact with the same e-mail or phone); the date is today or later; the site is active.
RG02 — the invitation carries a code (QR in the invitation e-mail, sent by module notifications on the event
       visitors_preregistration.invited); at reception `arrive` (or a scan of the code) creates the native
       visit of module 135 in one step, with the host, purpose and companions already filled in.
RG03 — only on the expected day (P01 days of tolerance, 0); an invitation not used by the end of the day
       expires (daily task visitors_preregistration_expire).
RG04 — `expected(entity, day)` is the list of visitors expected at reception.
"""
from __future__ import annotations

import datetime as dt
import secrets

from django.db.models import Q
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import RuleError, emit, transition

from .models import Invitation

I = Invitation.State  # noqa: E741


@receiver(pre_save, sender=Invitation)
def _check(sender, instance: Invitation, **_):
    if instance.pk:
        return
    if not (instance.visitor_id or instance.name.strip()):
        raise RuleError("RG01", "Choose a contact or give the visitor's name.", "name")
    if instance.expected_on < timezone.localdate():
        raise RuleError("RG01", "The visit is today or later.", "expected_on")
    if not instance.site.is_active or instance.site.entity_id != instance.entity_id:
        raise RuleError("RG01", "Choose an active site of the entity.", "site")
    if instance.visitor_id and not instance.name:
        instance.name = instance.visitor.name
    instance.token = secrets.token_urlsafe(18)


@receiver(post_save, sender=Invitation)
def _invited(sender, instance: Invitation, created, **_):
    if created:
        emit("visitors_preregistration.invited", instance, name=instance.name, email=instance.email,
             phone=instance.phone, code=instance.token, date=instance.expected_on.isoformat(), site=instance.site.name)


def _tolerance(entity_id) -> int:
    try:
        return int(get_setting("visitors_preregistration", "tolerance_days", entity=entity_id) or 0)
    except Exception:  # noqa: BLE001
        return 0


def _contact(inv: Invitation):
    from modules.contacts.models.contact import Contact
    if inv.visitor_id:
        return inv.visitor
    qs = Contact.objects.filter(entity_id=inv.entity_id, kind="person", archived_at__isnull=True)
    found = None
    if inv.email:
        found = qs.filter(email__iexact=inv.email).first()
    if found is None and inv.phone:
        found = qs.filter(phone=inv.phone).first()
    return found or Contact.objects.create(entity_id=inv.entity_id, kind="person", name=inv.name, email=inv.email,
                                           phone=inv.phone)


def arrive(inv: Invitation, *, actor=None, badge_number: str = "", **_):
    from modules.visitors.models import Visit
    today = timezone.localdate()
    if abs((today - inv.expected_on).days) > _tolerance(inv.entity_id):
        raise RuleError("RG03", "This invitation is for another day.")
    transition(inv, I.ARRIVED, allowed=(I.EXPECTED,), action="arrive")
    contact = _contact(inv)
    company = None
    if inv.company_name:
        from modules.contacts.models.contact import Contact
        company = Contact.objects.filter(entity_id=inv.entity_id, name__iexact=inv.company_name).exclude(
            kind="person").first()
    inv.visit = Visit.objects.create(entity_id=inv.entity_id, site=inv.site, visitor=contact, company=company,
                                     host=inv.host, purpose=inv.purpose, companions=inv.companions,
                                     badge_number=badge_number, created_by=actor,
                                     notes=f"Préinscrit (société : {inv.company_name})" if inv.company_name and
                                     company is None else "")
    inv.visitor = contact
    inv.save()
    return inv


def arrive_by_code(entity_id: int, token: str, actor=None) -> Invitation:
    inv = Invitation.objects.filter(entity_id=entity_id, token=token).first()
    if inv is None:
        raise RuleError("RG02", "Unknown invitation.")
    return arrive(inv, actor=actor)


def cancel(inv: Invitation, *, actor=None, **_):
    transition(inv, I.CANCELLED, allowed=(I.EXPECTED,), action="cancel")
    inv.save()
    return inv


def expected(entity_id: int, day: dt.date | None = None):
    day = day or timezone.localdate()
    return Invitation.objects.filter(entity_id=entity_id, state=I.EXPECTED, expected_on=day)


def expire(today=None) -> int:
    today = today or timezone.localdate()
    n = 0
    for inv in Invitation.objects.filter(state=I.EXPECTED).filter(Q(expected_on__lt=today)):
        if (today - inv.expected_on).days > _tolerance(inv.entity_id):
            inv.state = I.EXPIRED
            inv.save(update_fields=["state"])
            n += 1
    return n
