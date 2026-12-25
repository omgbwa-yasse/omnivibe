"""F23 — scheduled runs: nightly computation and reminders, monthly accrual, carry-over, expiry, holidays."""
from __future__ import annotations

import datetime as dt

from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr import interface as hr
from omni.core.activation import is_enabled
from omni.core.models import Entity

from .. import permissions as perms
from ..models import AlertSent, Anomaly, LeaveRequest, OvertimeEntry
from ..settings import as_int
from .balance import accrue_month, carry_over, expire_carried, reference_period
from .common import notify
from .compute import compute_range
from .leave import hr_ids, manager_ids
from .period import period_for, remind_closing
from .schedule import generate_holidays


def entities():
    return [e for e in Entity.objects.all() if is_enabled("attendance", e.pk)]


def once(entity_id: int, kind: str, object_id, key: str) -> bool:
    try:
        with transaction.atomic():
            AlertSent.objects.create(entity_id=entity_id, kind=kind, object_id=str(object_id), key=key)
        return True
    except IntegrityError:
        return False


def run_daily(on: dt.date | None = None) -> dict:
    """Compute yesterday (and the open days of the week, for late punches), then send the reminders."""
    today = on or timezone.localdate()
    out = {"days": 0, "alerts": 0}
    for entity in entities():
        period_for(entity.pk, today)
        start = today - dt.timedelta(days=7)
        for e in hr.working_employees(entity.pk, today - dt.timedelta(days=1)).select_related("employee_type"):
            out["days"] += compute_range(e, start, today - dt.timedelta(days=1))
        out["alerts"] += _reminders(entity.pk, today)
        out["alerts"] += remind_closing(entity.pk, today, as_int("period.close_reminder_days", entity.pk))
    return out


def _reminders(entity_id: int, today: dt.date) -> int:
    sent = 0
    delay = as_int("reminders.approval_days", entity_id)
    late = timezone.now() - dt.timedelta(days=delay)
    for req in LeaveRequest.objects.filter(entity_id=entity_id, submitted_at__lte=late, status__in=[
            LeaveRequest.Status.SUBMITTED, LeaveRequest.Status.MANAGER_APPROVED]).select_related("employee"):
        if once(entity_id, "N03", req.pk, str(today)):
            who = (manager_ids(req.employee) if req.status == LeaveRequest.Status.SUBMITTED else set()) | hr_ids(
                req.employee)
            notify("N03", req.employee, title=_("Absence %(n)s waits for your decision") % {"n": req.number},
                   recipients=who, link=f"/attendance/requests/{req.pk}")
            sent += 1
    for req in LeaveRequest.objects.filter(entity_id=entity_id, status=LeaveRequest.Status.APPROVED,
                                           absence_type__requires_attachment=True, attachment="").select_related(
            "employee", "absence_type"):
        due = req.starts_on + dt.timedelta(days=req.absence_type.attachment_days)
        if today >= due and once(entity_id, "N06", req.pk, "1"):
            notify("N06", req.employee, title=_("Supporting document missing for %(n)s") % {"n": req.number},
                   recipients=({req.employee.user_id} if req.employee.user_id else set())
                   | hr.hr_officers(req.employee, perms.VIEW_CONFIDENTIAL), link=f"/attendance/requests/{req.pk}")
            sent += 1
    yesterday = today - dt.timedelta(days=1)
    by_manager: dict[int, int] = {}
    for a in Anomaly.objects.filter(entity_id=entity_id, date=yesterday, status=Anomaly.Status.OPEN).select_related(
            "employee"):
        for m in manager_ids(a.employee):
            by_manager[m] = by_manager.get(m, 0) + 1
    for manager, n in by_manager.items():
        if once(entity_id, "N05", manager, str(yesterday)):
            from modules.hr.models import Employee
            any_e = Employee.objects.filter(entity_id=entity_id).first()
            notify("N05", any_e, title=_("%(n)s attendance anomalies on %(d)s") % {"n": n, "d": yesterday},
                   recipients={manager}, link="/attendance/anomalies")
            sent += 1
    for ot in OvertimeEntry.objects.filter(entity_id=entity_id, date=yesterday,
                                           status=OvertimeEntry.Status.PROPOSED).select_related("employee"):
        if once(entity_id, "N08", ot.pk, "1"):
            notify("N08", ot.employee, title=_("Overtime of %(e)s to approve") % {"e": ot.employee.full_name},
                   recipients=manager_ids(ot.employee), link="/attendance/overtime")
            sent += 1
    return sent


def run_monthly(on: dt.date | None = None) -> dict:
    """1st of the month: accrual of the previous month; new reference period: carry-over; expiry; holidays."""
    today = on or timezone.localdate()
    prev = today.replace(day=1) - dt.timedelta(days=1)
    out = {"accrued": 0, "carried": 0, "expired": 0, "holidays": 0}
    for entity in entities():
        out["accrued"] += accrue_month(entity.pk, prev.year, prev.month)
        start, _end = reference_period(entity.pk, today)
        if start == today.replace(day=1):
            out["carried"] += carry_over(entity.pk, start)
        out["expired"] += expire_carried(entity.pk, today)
        if today.month == 1:
            out["holidays"] += generate_holidays(entity.pk, today.year)
    return out
