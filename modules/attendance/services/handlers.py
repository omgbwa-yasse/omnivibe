"""F22 — reactions to the events of module 31 (subscribed in apps.ready)."""
from __future__ import annotations

import datetime as dt
import logging

from django.db import transaction
from django.utils import timezone

from modules.hr.models import Employee
from omni.core.activation import is_enabled
from omni.events import bus

from .. import events
from ..models import LeaveRequest

logger = logging.getLogger("omni.attendance")


def _employee(payload) -> Employee | None:
    e = Employee.objects.filter(pk=payload.get("employee_id")).first()
    if e is None or not is_enabled("attendance", e.entity_id):
        return None
    return e


def on_suspension(event: str, payload: dict) -> None:
    """Suspended days are not due; accrual follows the type's « counts as service »."""
    e = _employee(payload)
    if e is None:
        return
    from .compute import compute_range
    start = timezone.localdate() - dt.timedelta(days=31)
    compute_range(e, start, timezone.localdate() - dt.timedelta(days=1))


@transaction.atomic
def on_exit(event: str, payload: dict) -> None:
    """RG30 — after the exit: future requests cancelled, final balances sent to 32 Paie."""
    e = _employee(payload)
    if e is None:
        return
    e.refresh_from_db()
    left = e.left_on or timezone.localdate()
    future = LeaveRequest.objects.filter(employee=e, starts_on__gt=left).exclude(
        status__in=[LeaveRequest.Status.CANCELLED, LeaveRequest.Status.REJECTED])
    future.update(status=LeaveRequest.Status.CANCELLED, decision_note="exit")
    from .balance import balances_of
    final = [{**b, **{k: str(b[k]) for k in ("earned", "taken", "adjusted", "expired", "balance", "pending",
                                                "available")},
              "period_start": str(b["period_start"]), "period_end": str(b["period_end"])}
             for b in balances_of(e, left)]
    events.emit(events.FINAL_BALANCE, employee_id=str(e.pk), entity_id=e.entity_id, left_on=str(left),
                balances=final)


def _recompute(entity_id, employee_ids: set[str], start: dt.date, end: dt.date) -> None:
    from .compute import recompute_after
    if not is_enabled("attendance", entity_id):
        return
    for e in Employee.objects.filter(pk__in=employee_ids, entity_id=entity_id):
        recompute_after(e, start, end)


def on_roster_published(event: str, payload: dict) -> None:
    """RG05 — the past days of a roster published late follow its shifts."""
    _recompute(payload["entity_id"], {s["employee_id"] for s in payload.get("shifts", [])},
               dt.date.fromisoformat(payload["starts_on"]), dt.date.fromisoformat(payload["ends_on"]))


def on_shift_changed(event: str, payload: dict) -> None:
    """RG05 — a published shift moved, cancelled or swapped: both employees and both days."""
    states = [x for x in (payload.get("before"), payload.get("after")) if x]
    days = {dt.date.fromisoformat(x["date"]) for x in states if x.get("date")}
    people = {x["employee_id"] for x in states if x.get("employee_id")} | {payload["employee_id"]}
    for day in days:
        _recompute(payload["entity_id"], people, day, day)


def subscribe() -> None:
    bus.subscribe("shifts.published", on_roster_published)
    bus.subscribe("shifts.changed", on_shift_changed)
    bus.subscribe("hr.contract_suspended", on_suspension)
    bus.subscribe("hr.contract_resumed", on_suspension)
    bus.subscribe("hr.exit_confirmed", on_exit)
