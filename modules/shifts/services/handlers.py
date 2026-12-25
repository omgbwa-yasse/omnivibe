"""F16 — reactions to the events of module 31: future shifts of a leaving or suspended employee are cancelled."""
from __future__ import annotations

import datetime as dt
import logging

from django.db import transaction
from django.utils import timezone

from modules.hr.models import Employee
from omni.events import bus

from ..models import Roster, Shift
from .common import managers_of, notify
from .roster import cancel_shift

logger = logging.getLogger("omni.shifts")


def _date(value, default: dt.date) -> dt.date:
    try:
        return dt.date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return default


@transaction.atomic
def cancel_from(employee: Employee, start: dt.date, end: dt.date | None, reason: str) -> int:
    n = 0
    qs = Shift.objects.filter(employee=employee, date__gte=start, status=Shift.Status.PLANNED).exclude(
        roster__status=Roster.Status.LOCKED).select_related("roster")
    if end:
        qs = qs.filter(date__lte=end)
    for s in qs:
        cancel_shift(actor=None, shift=s, reason=reason)
        n += 1
    if n:
        from .. import permissions as perms
        notify("N02", entity_id=employee.entity_id, recipients=managers_of(employee, perms.PLAN),
               title=f"{employee.full_name}: {n} shift(s) cancelled ({reason})")
    return n


def on_exit(event: str, payload: dict) -> None:
    e = Employee.objects.filter(pk=payload.get("employee_id")).first()
    if e is not None:
        end = _date(payload.get("effective_on"), e.left_on or timezone.localdate())
        cancel_from(e, end + dt.timedelta(days=1), None, "exit")


def on_suspension(event: str, payload: dict) -> None:
    e = Employee.objects.filter(pk=payload.get("employee_id")).first()
    if e is not None:
        # Open-ended until the resumption: the planner re-plans once the contract is resumed.
        start = _date(payload.get("starts_on_suspension"), timezone.localdate())
        cancel_from(e, start, None, "suspension")


def subscribe() -> None:
    bus.subscribe("hr.exit_confirmed", on_exit)
    bus.subscribe("hr.contract_suspended", on_suspension)
