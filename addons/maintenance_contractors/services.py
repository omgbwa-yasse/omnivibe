"""Maintenance contractors.

RG01 — only an active contractor whose contract and accreditation are valid today is asked.
RG02 — quote > 0, then order: the work order gets the contractor's name through the maintenance module's own service
       (update_work_order), with the actor's rights.
RG03 — arrival on site after `response_hours` from the order marks the response time as missed.
RG04 — done: the invoiced amount is ≤ the quote + P01 % (10) unless a reason is given; the work order's
       subcontracting cost is set through the module's service; a rating 1–5 updates the contractor's average.
"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db.models import Avg
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import D, RuleError, transition

from .models import Assignment, Contractor

A = Assignment.State


def _valid(c: Contractor, today: dt.date) -> bool:
    return c.is_active and (c.contract_until is None or c.contract_until >= today) and (
        c.accreditation_until is None or c.accreditation_until >= today)


def ask(a: Assignment, *, actor=None, **_):
    if not _valid(a.contractor, timezone.localdate()):
        raise RuleError("RG01", "This contractor's contract or accreditation is not valid.")
    return a


def quote(a: Assignment, *, actor=None, amount=None, **_):
    ask(a)
    q = D(amount)
    if q <= 0:
        raise RuleError("RG02", "Give the amount of the quote.", "amount")
    transition(a, A.QUOTED, allowed=(A.ASKED, A.QUOTED), action="quote")
    a.quote = q
    a.save()
    return a


def order(a: Assignment, *, actor=None, **_):
    from modules.maintenance.services.work import update_work_order
    ask(a)
    transition(a, A.ORDERED, allowed=(A.QUOTED,), action="order")
    update_work_order(actor=actor, work_order=a.work_order, changes={"contractor": a.contractor.name})
    a.ordered_at = timezone.now()
    a.save()
    return a


def arrived(a: Assignment, *, actor=None, **_):
    if a.state != A.ORDERED or a.arrived_at:
        raise RuleError("RG03", "The contractor is already on site, or not ordered.")
    a.arrived_at = timezone.now()
    a.late = a.arrived_at > a.ordered_at + dt.timedelta(hours=a.contractor.response_hours)
    a.save()
    return a


def done(a: Assignment, *, actor=None, invoiced=None, score=None, reason: str = "", **_):
    from modules.maintenance.services.work import update_work_order
    inv = D(invoiced)
    try:
        tol = Decimal(str(get_setting("maintenance_contractors", "overrun_percent", entity=a.entity_id) or 10))
    except Exception:  # noqa: BLE001
        tol = Decimal(10)
    if inv <= 0:
        raise RuleError("RG04", "Give the invoiced amount.", "invoiced")
    if inv > a.quote * (1 + tol / 100) and not reason.strip():
        raise RuleError("RG04", "The invoice is above the quote: give the reason.", "reason")
    if score not in (None, ""):
        score = int(score)
        if not 1 <= score <= 5:
            raise RuleError("RG04", "The rating is from 1 to 5.", "score")
    transition(a, A.DONE, allowed=(A.ORDERED,), action="done")
    a.invoiced, a.score = inv, score or None
    a.save()
    update_work_order(actor=actor, work_order=a.work_order, changes={"external_cost": inv})
    c = a.contractor
    c.rating = Assignment.objects.filter(contractor=c, score__isnull=False).aggregate(r=Avg("score"))["r"]
    c.save()
    return a


def cancel(a: Assignment, *, actor=None, **_):
    transition(a, A.CANCELLED, allowed=(A.ASKED, A.QUOTED, A.ORDERED), action="cancel")
    a.save()
    return a
