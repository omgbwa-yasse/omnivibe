"""Public interface of module 33 for the other modules (32 Paie, 78 Planning d'équipes)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db.models import Count

from .models import LeaveRequest


def approved_absences(employee_ids, start: dt.date, end: dt.date) -> dict[str, list[tuple[dt.date, dt.date]]]:
    """Approved absences overlapping [start, end], per employee id (str). Confidential types are not detailed."""
    out: dict[str, list[tuple[dt.date, dt.date]]] = {}
    for emp, s, e in LeaveRequest.objects.filter(employee_id__in=list(employee_ids),
                                                 status=LeaveRequest.Status.APPROVED, starts_on__lte=end,
                                                 ends_on__gte=start).values_list("employee_id", "starts_on",
                                                                                 "ends_on"):
        out.setdefault(str(emp), []).append((s, e))
    return out


def period_closed(entity_id: int, start: dt.date) -> bool:
    """True if the attendance period starting on `start` is closed (32 Paie, RG07)."""
    from .models import AttendancePeriod
    return AttendancePeriod.objects.filter(entity_id=entity_id, starts_on=start,
                                           status=AttendancePeriod.Status.CLOSED).exists()


def payroll_inputs(employee_ids, start: dt.date, end: dt.date) -> dict[str, dict[str, Decimal]]:
    """Inputs of 32 Paie per employee: approved overtime hours per rule (`overtime.<code>`) and unpaid absence
    days (`absence.unpaid`: unjustified absences and absences of an unpaid type)."""
    from django.db.models import Q, Sum

    from .models import AttendanceDay, OvertimeEntry
    out: dict[str, dict[str, Decimal]] = {}
    for emp, code, minutes in OvertimeEntry.objects.filter(
            employee_id__in=list(employee_ids), date__gte=start, date__lte=end,
            status=OvertimeEntry.Status.APPROVED).values("employee_id", "rule__code").annotate(
            m=Sum("minutes")).values_list("employee_id", "rule__code", "m"):
        out.setdefault(str(emp), {})[f"overtime.{code}"] = (Decimal(minutes) / 60).quantize(Decimal("0.01"))
    unpaid = Q(status=AttendanceDay.Status.ABSENT) | Q(absence_type__paid=False)
    for emp, n in AttendanceDay.objects.filter(unpaid, employee_id__in=list(employee_ids), date__gte=start,
                                               date__lte=end).values("employee_id").annotate(
            n=Count("id")).values_list("employee_id", "n"):
        out.setdefault(str(emp), {})["absence.unpaid"] = Decimal(n)
    return out


def leave_days_to_pay(employee, on: dt.date) -> Decimal:
    """Days of paid leave still available on `on` (final settlement of 32 Paie)."""
    from .services.balance import balances_of
    return sum((Decimal(str(b["available"])) for b in balances_of(employee, on)), Decimal("0"))
