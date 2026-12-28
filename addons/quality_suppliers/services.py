"""Supplier quality (ISO 9001 § 8.4).

RG01 — a non-conformity of module quality with source "supplier" is charged to one supplier (Incident); its
       severity weighs on the quality mark: 10 − 1 per minor, 3 per major, 5 per critical (never below 0).
RG02 — evaluation score = quality × P01 % + delivery × P02 % + price × P03 % + service × rest (default 40/30/15/15);
       grade A ≥ 8, B ≥ 6, C below. A grade C puts an approved supplier under watch; two C in a row block it.
RG03 — approving needs a compliant (or with reservations) audit for a critical supplier; a non-compliant audit
       puts it under watch.
"""
from __future__ import annotations

from decimal import Decimal

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from omni.core.settings import get_setting
from omni.sector import RuleError, emit, transition

from .models import Audit, Evaluation, Incident, Supplier

S = Supplier.State
PENALTY = {"minor": 1, "major": 3, "critical": 5}


def _w(entity_id, key, default) -> Decimal:
    try:
        return Decimal(str(get_setting("quality_suppliers", key, entity=entity_id) or default))
    except Exception:  # noqa: BLE001
        return Decimal(default)


@receiver(pre_save, sender=Incident)
def _check_incident(sender, instance: Incident, **_):
    nc = instance.nonconformity
    if nc.source != "supplier":
        raise RuleError("RG01", "Only a non-conformity with source « supplier » is charged to a supplier.")
    if nc.entity_id != instance.supplier.entity_id:
        raise RuleError("RG01", "Choose a non-conformity of the entity.")
    instance.entity_id = instance.supplier.entity_id


@receiver(pre_save, sender=Evaluation)
def _score(sender, instance: Evaluation, **_):
    for f in ("delivery", "price", "service"):
        if not Decimal(0) <= getattr(instance, f) <= Decimal(10):
            raise RuleError("RG02", "Marks are between 0 and 10.", f)
    if instance.period_end < instance.period_start:
        raise RuleError("RG02", "The period ends after it starts.", "period_end")
    ncs = [i.nonconformity for i in Incident.objects.filter(
        supplier=instance.supplier, nonconformity__detected_on__range=(instance.period_start, instance.period_end)
    ).select_related("nonconformity") if i.nonconformity.status != "cancelled"]
    instance.nc_count = len(ncs)
    instance.quality = Decimal(max(0, 10 - sum(PENALTY.get(n.severity, 1) for n in ncs)))
    e = instance.supplier.entity_id
    wq, wd, wp = _w(e, "weight_quality", 40), _w(e, "weight_delivery", 30), _w(e, "weight_price", 15)
    ws = Decimal(100) - wq - wd - wp
    if ws < 0:
        raise RuleError("RG02", "The weights exceed 100 %.")
    instance.score = ((instance.quality * wq + instance.delivery * wd + instance.price * wp + instance.service * ws)
                      / 100).quantize(Decimal("0.1"))
    instance.grade = "A" if instance.score >= 8 else "B" if instance.score >= 6 else "C"


@receiver(post_save, sender=Evaluation)
def _graded(sender, instance: Evaluation, created, **_):
    if not created:
        return
    sup = instance.supplier
    previous = sup.last_grade
    sup.last_grade = instance.grade
    if instance.grade == "C" and sup.state in (S.APPROVED, S.CONDITIONAL):
        sup.state = S.BLOCKED if previous == "C" else S.CONDITIONAL
        emit("quality_suppliers.downgraded", sup, state=sup.state, grade="C")
    sup.save(update_fields=["last_grade", "state"])


@receiver(post_save, sender=Audit)
def _audited(sender, instance: Audit, created, **_):
    sup = instance.supplier
    if created and instance.result == "ko" and sup.state == S.APPROVED:
        sup.state = S.CONDITIONAL
        sup.save(update_fields=["state"])
        emit("quality_suppliers.downgraded", sup, state=sup.state, grade="")


def approve(s: Supplier, *, actor=None, **_):
    if s.critical:
        last = Audit.objects.filter(supplier=s).first()
        if last is None or last.result == "ko":
            raise RuleError("RG03", "A critical supplier is approved after a satisfactory audit.")
    transition(s, S.APPROVED, allowed=(S.PENDING, S.CONDITIONAL, S.BLOCKED), action="approve")
    s.save()
    return s


def block(s: Supplier, *, actor=None, **_):
    transition(s, S.BLOCKED, allowed=(S.PENDING, S.APPROVED, S.CONDITIONAL), action="block")
    s.save()
    emit("quality_suppliers.downgraded", s, state=s.state, grade=s.last_grade)
    return s
