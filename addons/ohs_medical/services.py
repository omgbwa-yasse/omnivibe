"""Occupational medicine.

RG01 — a visit is recorded once, with a date that is not in the future and a fitness outcome.
RG02 — "fit with restrictions" and "temporarily unfit" need the restrictions written (no medical detail: only
       what the employer must respect).
RG03 — a periodic visit, once done, plans the next one after the periodicity (P01, months); an unfit outcome plans
       a return-to-work visit instead.
RG04 — overdue visits are listed (due date passed, still planned).
"""
from __future__ import annotations

import datetime as dt

from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import RuleError, assign_number, emit, transition

from .models import Visit


def _months(entity_id) -> int:
    try:
        return int(get_setting("ohs_medical", "periodicity_months", entity=entity_id) or 24)
    except Exception:  # noqa: BLE001
        return 24


def add_months(d: dt.date, n: int) -> dt.date:
    y, m = divmod(d.month - 1 + n, 12)
    year, month = d.year + y, m + 1
    for day in (d.day, 30, 29, 28):
        try:
            return dt.date(year, month, day)
        except ValueError:
            continue
    return dt.date(year, month, 28)


def record(v: Visit, *, actor=None, outcome: str = "", done_on=None, restrictions: str = "", **_):
    today = timezone.localdate()
    done = dt.date.fromisoformat(str(done_on)) if done_on else today
    if done > today:
        raise RuleError("RG01", "The visit date cannot be in the future.", "done_on")
    if outcome not in {c for c, _l in Visit.Outcome.choices if c}:
        raise RuleError("RG01", "Choose the fitness outcome.", "outcome")
    if outcome in (Visit.Outcome.RESTRICTED, Visit.Outcome.TEMP_UNFIT) and not restrictions.strip():
        raise RuleError("RG02", "Write the restrictions the employer must respect.", "restrictions")
    transition(v, Visit.State.DONE, allowed=(Visit.State.PLANNED,), action="record")
    if not v.number:
        assign_number(v, name="ohs_medical.visit", pattern="VM-{YYYY}-{SEQ:4}")
    v.outcome, v.done_on, v.restrictions = outcome, done, restrictions.strip()
    v.save()
    nxt = None
    if outcome in (Visit.Outcome.TEMP_UNFIT, Visit.Outcome.UNFIT):
        nxt = Visit.objects.create(entity_id=v.entity_id, employee=v.employee, kind=Visit.Kind.RETURN,
                                   due_on=done + dt.timedelta(days=30), doctor=v.doctor)
    elif v.kind in (Visit.Kind.PERIODIC, Visit.Kind.HIRING, Visit.Kind.RETURN):
        nxt = Visit.objects.create(entity_id=v.entity_id, employee=v.employee, kind=Visit.Kind.PERIODIC,
                                   due_on=add_months(done, _months(v.entity_id)), doctor=v.doctor)
    emit("ohs_medical.recorded", v, outcome=outcome, next_id=getattr(nxt, "pk", None))
    return v


def cancel(v: Visit, *, actor=None, **_):
    transition(v, Visit.State.CANCELLED, allowed=(Visit.State.PLANNED,), action="cancel")
    v.save()
    return v


def overdue(entity_id: int):
    return Visit.objects.filter(entity_id=entity_id, state=Visit.State.PLANNED, due_on__lt=timezone.localdate())
