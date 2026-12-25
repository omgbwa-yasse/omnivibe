"""SD09 — periods (F17, RG26), timesheets (F16, RG25), regularizations."""
from __future__ import annotations

import calendar
import datetime as dt
from collections import defaultdict
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr import interface as hr
from modules.hr.models import Employee
from omni.core import audit
from omni.core.errors import InvalidTransition

from .. import events
from .. import permissions as perms
from ..models import (
    Anomaly,
    AttendanceDay,
    AttendancePeriod,
    LeaveRequest,
    OvertimeEntry,
    Regularization,
    Timesheet,
)
from ..settings import as_bool
from .common import actor_or_none, is_self, notify, require, require_entity

P = AttendancePeriod.Status


def month_bounds(day: dt.date) -> tuple[dt.date, dt.date]:
    return day.replace(day=1), day.replace(day=calendar.monthrange(day.year, day.month)[1])


def period_for(entity_id: int, day: dt.date) -> AttendancePeriod:
    start, end = month_bounds(day)
    p, _c = AttendancePeriod.objects.get_or_create(entity_id=entity_id, starts_on=start, defaults={"ends_on": end})
    return p


def is_closed(entity_id: int, day: dt.date) -> bool:
    return AttendancePeriod.objects.filter(entity_id=entity_id, starts_on__lte=day, ends_on__gte=day,
                                           status=P.CLOSED).exists()


def totals(employee: Employee, start: dt.date, end: dt.date) -> dict:
    """F16 — the figures of a timesheet and of the payroll payload (minutes; days by absence type)."""
    days = AttendanceDay.objects.filter(employee=employee, date__gte=start, date__lte=end)
    agg = days.aggregate(planned=Sum("planned_minutes"), worked=Sum("worked_minutes"), late=Sum("late_minutes"),
                         night=Sum("night_minutes"), absence=Sum("absence_minutes"))
    status_counts = dict(days.values_list("status").annotate(n=Count("id")))
    absences: dict[str, Decimal] = defaultdict(Decimal)
    for r in LeaveRequest.objects.filter(employee=employee, status=LeaveRequest.Status.APPROVED,
                                         starts_on__lte=end, ends_on__gte=start).select_related("absence_type"):
        share = r.days
        if r.starts_on < start or r.ends_on > end:     # request across months: count the days of the period
            share = Decimal(days.filter(absence_type=r.absence_type, date__gte=max(start, r.starts_on),
                                        date__lte=min(end, r.ends_on)).count())
        absences[r.absence_type.code] += share
    overtime: dict[str, int] = defaultdict(int)
    for code, minutes in OvertimeEntry.objects.filter(employee=employee, date__gte=start, date__lte=end,
                                                      status=OvertimeEntry.Status.APPROVED).values_list(
            "rule__code").annotate(m=Sum("minutes")):
        overtime[code] += minutes
    return {"planned_minutes": agg["planned"] or 0, "worked_minutes": agg["worked"] or 0,
            "late_minutes": agg["late"] or 0, "night_minutes": agg["night"] or 0,
            "absence_minutes": agg["absence"] or 0,
            "worked_days": status_counts.get(AttendanceDay.Status.PRESENT, 0),
            "unjustified_days": status_counts.get(AttendanceDay.Status.ABSENT, 0),
            "suspended_days": status_counts.get(AttendanceDay.Status.SUSPENDED, 0),
            "absences": {k: str(v) for k, v in absences.items()}, "overtime_minutes": dict(overtime)}


def timesheet(employee: Employee, period: AttendancePeriod) -> Timesheet:
    ts, _c = Timesheet.objects.get_or_create(period=period, employee=employee, defaults={"entity_id": period.entity_id})
    if period.status == P.OPEN:
        ts.totals = totals(employee, period.starts_on, period.ends_on)
        ts.save(update_fields=["totals", "updated_at"])
    return ts


@transaction.atomic
def validate_timesheet(*, actor, ts: Timesheet) -> Timesheet:
    """F16 — employee (if P26) then manager; RG25: no open anomaly."""
    if ts.period.status != P.OPEN:
        raise InvalidTransition(ts.period.status, "validate")
    employee = ts.employee
    open_anomalies = Anomaly.objects.filter(employee=employee, status=Anomaly.Status.OPEN,
                                            date__gte=ts.period.starts_on, date__lte=ts.period.ends_on).count()
    if is_self(actor, employee):
        if ts.status != Timesheet.Status.DRAFT:
            raise InvalidTransition(ts.status, "validate")
        ts.status, ts.employee_at = Timesheet.Status.EMPLOYEE_OK, timezone.now()
        ts.save(update_fields=["status", "employee_at", "updated_at"])
        return ts
    require(actor, perms.CORRECT, employee)
    if ts.status == Timesheet.Status.VALIDATED:
        raise InvalidTransition(ts.status, "validate")
    if as_bool("timesheet.employee_validation", ts.entity_id) and ts.status == Timesheet.Status.DRAFT:
        raise ValidationError({"__all__": [_("The employee validates the timesheet first.")]})
    if open_anomalies:
        raise ValidationError({"__all__": [_("%(n)s anomalies are still open (RG25).") % {"n": open_anomalies}]})
    ts.totals = totals(employee, ts.period.starts_on, ts.period.ends_on)
    ts.status, ts.validated_by, ts.validated_at = Timesheet.Status.VALIDATED, actor, timezone.now()
    ts.save(update_fields=["status", "totals", "validated_by", "validated_at", "updated_at"])
    return ts


@transaction.atomic
def close_period(*, actor, period: AttendancePeriod, force_reason: str = "") -> AttendancePeriod:
    """F17 — no open anomaly; timesheets validated (or forced with a reason); then locked and sent to payroll."""
    require_entity(actor, perms.CLOSE_PERIOD, period.entity_id)
    if period.status != P.OPEN:
        raise InvalidTransition(period.status, "close")
    if period.ends_on >= timezone.localdate():
        raise ValidationError({"__all__": [_("A period is closed once it is over.")]})
    from .compute import compute_range
    employees = list(hr.working_employees(period.entity_id, period.ends_on)) + list(
        Employee.objects.filter(entity_id=period.entity_id, left_on__gte=period.starts_on,
                                left_on__lte=period.ends_on))
    for e in employees:
        compute_range(e, period.starts_on, period.ends_on)
    anomalies = Anomaly.objects.filter(entity_id=period.entity_id, status=Anomaly.Status.OPEN,
                                       date__gte=period.starts_on, date__lte=period.ends_on)
    if anomalies.exists():
        raise ValidationError({"__all__": [_("%(n)s anomalies are open: settle them first.")
                                           % {"n": anomalies.count()}]})
    payload = []
    for e in employees:
        ts = timesheet(e, period)
        if ts.status != Timesheet.Status.VALIDATED:
            if not force_reason.strip():
                raise ValidationError({"__all__": [_("Timesheet of %(e)s not validated.") % {"e": e.full_name}]})
            ts.forced_reason = force_reason
        ts.totals = totals(e, period.starts_on, period.ends_on)
        ts.save()
        regs = list(Regularization.objects.filter(period=period, employee=e).values(
            "about_date", "kind", "minutes", "days", "reason"))
        payload.append({"employee_id": str(e.pk), "number": e.number, **ts.totals,
                        "regularizations": [{**r, "about_date": str(r["about_date"]), "days": str(r["days"])}
                                            for r in regs]})
    period.status, period.closed_at, period.closed_by = P.CLOSED, timezone.now(), actor_or_none(actor)
    period.save(update_fields=["status", "closed_at", "closed_by", "updated_at"])
    audit.log(actor=actor, action="attendance.period_closed", obj=period, data={"employees": len(payload),
                                                                                "forced": bool(force_reason)})
    events.emit(events.PERIOD_CLOSED, entity_id=period.entity_id, period_id=str(period.pk),
                starts_on=str(period.starts_on), ends_on=str(period.ends_on), employees=payload)
    return period


@transaction.atomic
def reopen_period(*, actor, period: AttendancePeriod, reason: str) -> AttendancePeriod:
    require_entity(actor, perms.REOPEN_PERIOD, period.entity_id)
    if period.status != P.CLOSED:
        raise InvalidTransition(period.status, "reopen")
    if not reason.strip():
        raise ValidationError({"reason": [_("A reason is required.")]})
    period.status, period.reopen_reason = P.OPEN, reason
    period.save(update_fields=["status", "reopen_reason", "updated_at"])
    audit.log(actor=actor, action="attendance.period_reopened", obj=period, data={"reason": reason})
    events.emit(events.PERIOD_REOPENED, entity_id=period.entity_id, period_id=str(period.pk), reason=reason)
    return period


@transaction.atomic
def regularize(*, actor, employee: Employee, about_date: dt.date, kind: str, reason: str, minutes: int = 0,
               days: Decimal = Decimal("0")) -> Regularization:
    """RG26 — a correction of a closed day goes to the first open period after it."""
    require(actor, perms.CORRECT, employee)
    if not is_closed(employee.entity_id, about_date):
        raise ValidationError({"about_date": [_("This day is not closed: correct it directly.")]})
    if not reason.strip():
        raise ValidationError({"reason": [_("A reason is required.")]})
    day = about_date
    while is_closed(employee.entity_id, day):
        day = month_bounds(day)[1] + dt.timedelta(days=1)
    target = period_for(employee.entity_id, day)
    reg = Regularization.objects.create(entity_id=employee.entity_id, employee=employee, period=target,
                                        about_date=about_date, kind=kind, minutes=minutes, days=days, reason=reason,
                                        created_by=actor_or_none(actor))
    audit.log(actor=actor, action="attendance.regularized", obj=employee,
              data={"about": str(about_date), "kind": kind, "minutes": minutes, "days": str(days)})
    return reg


def remind_closing(entity_id: int, on: dt.date, days_before: int) -> int:
    """N11 — open anomalies before the end of the period."""
    start, end = month_bounds(on)
    if (end - on).days != days_before:
        return 0
    n = Anomaly.objects.filter(entity_id=entity_id, status=Anomaly.Status.OPEN, date__gte=start,
                               date__lte=end).count()
    if not n:
        return 0
    e = Employee.objects.filter(entity_id=entity_id).first()
    if e is None:
        return 0
    notify("N11", e, title=_("Closing on %(d)s: %(n)s anomalies open") % {"d": end, "n": n},
           recipients=hr.hr_officers(e, perms.CLOSE_PERIOD), link="/attendance/periods")
    return 1
