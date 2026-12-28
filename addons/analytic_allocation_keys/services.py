"""Allocation keys.

RG01 — the sections of a key belong to its axis; quantities are ≥ 0 and their total is > 0.
RG02 — basis headcount: the quantity of a section is the number of active employees of its unit (recomputed).
RG03 — percentage = quantity / total, 4 decimals; the rounding rest goes to the largest share, so the total is
       exactly 100 %.
RG04 — `apply` writes the percentages into the distribution rule fed by the key (module analytic, its own checks
       and rights apply).
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from django.db.models.signals import pre_save
from django.dispatch import receiver

from omni.sector import RuleError

from .models import Key, KeyValue

Q4 = Decimal("0.0001")


@receiver(pre_save, sender=KeyValue)
def _check(sender, instance: KeyValue, **_):
    if instance.section.axis_id != instance.key.axis_id:
        raise RuleError("RG01", "Choose a section of the axis of the key.", "section")
    if instance.quantity < 0:
        raise RuleError("RG01", "A quantity cannot be negative.", "quantity")


def _headcount(key: Key) -> None:
    from modules.hr.models import Employee
    for v in key.values.select_related("section"):
        unit_id = v.section.unit_id
        n = Employee.objects.filter(entity_id=key.entity_id, unit_id=unit_id).exclude(
            status__in=("draft", "left")).count() if unit_id else 0
        KeyValue.objects.filter(pk=v.pk).update(quantity=n)


def compute(key: Key, *, actor=None, **_):
    if key.basis == Key.Basis.HEADCOUNT:
        _headcount(key)
    values = list(key.values.select_related("section"))
    total = sum((Decimal(v.quantity) for v in values), Decimal(0))
    if total <= 0:
        raise RuleError("RG01", "The total of the quantities must be above zero.")
    rows = [{"section_id": str(v.section_id), "section": v.section.code,
             "percent": (Decimal(v.quantity) * 100 / total).quantize(Q4, rounding=ROUND_HALF_UP)}
            for v in values if v.quantity > 0]
    rest = Decimal(100) - sum(r["percent"] for r in rows)
    if rest:
        max(rows, key=lambda r: r["percent"])["percent"] += rest
    key.percentages = [{**r, "percent": str(r["percent"])} for r in rows]
    key.save()
    return key


def apply(key: Key, *, actor=None, **_):
    from modules.analytic.services import save_rule
    if key.rule is None:
        raise RuleError("RG04", "Choose the distribution rule this key feeds.", "rule")
    compute(key)
    r = key.rule
    save_rule(actor=actor, axis=r.axis, name=r.name, account_prefix=r.account_prefix, journal_code=r.journal_code,
              priority=getattr(r, "priority", 10), starts_on=r.starts_on, ends_on=r.ends_on, rule=r,
              shares=[{"section_id": p["section_id"], "percent": p["percent"]} for p in key.percentages])
    return key
