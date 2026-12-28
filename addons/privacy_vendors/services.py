"""Processors (GDPR art. 28 and 44-49; Cameroon law 2024-017 as configured).

RG01 — a processor is approved only with a signed processing agreement and, when it processes data outside the
       entity's country, a transfer safeguard.
RG02 — a satisfactory review sets the next review P01 months later (12); an unsatisfactory one suspends the
       processor; with reservations keeps it approved and halves the interval.
RG03 — `due()` lists approved processors whose agreement has ended or whose review is late; the daily task
       privacy_vendors_alerts raises privacy_vendors.attention for each.
RG04 — approving a processor writes its name into the "processors" field of the processings entrusted
       (module privacy), so the record of processing activities stays complete.
"""
from __future__ import annotations

import datetime as dt

from django.db.models import Q
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import RuleError, emit, transition

from .models import Review, Vendor

V = Vendor.State


def _months(entity_id: int) -> int:
    try:
        return int(get_setting("privacy_vendors", "review_months", entity=entity_id) or 12)
    except Exception:  # noqa: BLE001
        return 12


def _add_months(d: dt.date, n: int) -> dt.date:
    y, m = divmod(d.month - 1 + n, 12)
    return dt.date(d.year + y, m + 1, min(d.day, 28))


def _home(entity_id: int) -> str:
    from omni.core.models import Entity
    return (Entity.objects.filter(pk=entity_id).values_list("country", flat=True).first() or "CM").upper()


def approve(v: Vendor, *, actor=None, **_):
    if not v.dpa_signed_on:
        raise RuleError("RG01", "Record the signed processing agreement first.", "dpa_signed_on")
    if v.country.upper() != _home(v.entity_id) and not v.safeguard.strip():
        raise RuleError("RG01", "Processing abroad: give the transfer safeguard.", "safeguard")
    transition(v, V.APPROVED, allowed=(V.PENDING, V.SUSPENDED), action="approve")
    if not v.next_review_on:
        v.next_review_on = _add_months(timezone.localdate(), _months(v.entity_id))
    v.save()
    for p in v.processings.all():
        names = [x.strip() for x in p.processors.splitlines() if x.strip()]
        if v.name not in names:
            p.processors = "\n".join([*names, v.name])
            p.save(update_fields=["processors"])
    emit("privacy_vendors.approved", v, name=v.name)
    return v


def suspend(v: Vendor, *, actor=None, **_):
    transition(v, V.SUSPENDED, allowed=(V.APPROVED, V.PENDING), action="suspend")
    v.save()
    emit("privacy_vendors.suspended", v, name=v.name)
    return v


def end(v: Vendor, *, actor=None, **_):
    transition(v, V.ENDED, allowed=(V.PENDING, V.APPROVED, V.SUSPENDED), action="end")
    v.save()
    return v


@receiver(post_save, sender=Review)
def _reviewed(sender, instance: Review, created, **_):
    if not created:
        return
    v, n = instance.vendor, _months(instance.vendor.entity_id)
    if instance.verdict == Review.Verdict.KO:
        if v.state in (V.APPROVED, V.PENDING):
            suspend(v)
        return
    v.next_review_on = _add_months(instance.date, n if instance.verdict == Review.Verdict.OK else max(1, n // 2))
    v.save(update_fields=["next_review_on"])


def due(entity_id: int | None = None, today: dt.date | None = None):
    today = today or timezone.localdate()
    qs = Vendor.objects.filter(state=V.APPROVED).filter(Q(dpa_ends_on__lt=today) | Q(next_review_on__lt=today))
    return qs.filter(entity_id=entity_id) if entity_id else qs


def alerts(today=None) -> int:
    n = 0
    for v in due(today=today):
        emit("privacy_vendors.attention", v, name=v.name,
             reason="agreement_ended" if v.dpa_ends_on and v.dpa_ends_on < (today or timezone.localdate())
             else "review_late")
        n += 1
    return n
