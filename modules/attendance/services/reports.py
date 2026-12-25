"""R01–R10 — reports of module 33 (docs/02 §6). Inputs are already restricted to visible employees."""
from __future__ import annotations

import datetime as dt
import statistics
from collections import defaultdict
from decimal import Decimal

from django.db.models import Count, Q, QuerySet, Sum

from ..models import AbsenceType, Anomaly, AttendanceDay, LeaveRequest, OvertimeEntry, Timesheet
from .balance import balances_of
from .period import period_for

EXCLUDED_FROM_ABSENTEEISM = ("CP", "FORM", "REC")


def today(employees: QuerySet, on: dt.date) -> dict:
    """R01."""
    days = AttendanceDay.objects.filter(employee__in=employees, date=on)
    counts = dict(days.values_list("status").annotate(n=Count("id")))
    absent_today = LeaveRequest.objects.filter(employee__in=employees, status=LeaveRequest.Status.APPROVED,
                                               starts_on__lte=on, ends_on__gte=on).count()
    return {"date": on.isoformat(), "employees": employees.count(), "statuses": counts,
            "on_leave": absent_today, "late": days.filter(late_minutes__gt=0).count(),
            "pending_requests": LeaveRequest.objects.filter(employee__in=employees, status__in=[
                LeaveRequest.Status.SUBMITTED, LeaveRequest.Status.MANAGER_APPROVED]).count(),
            "open_anomalies": Anomaly.objects.filter(employee__in=employees, status=Anomaly.Status.OPEN).count()}


def absenteeism(employees: QuerySet, start: dt.date, end: dt.date) -> dict:
    """R02 (ISO 30414) — absence hours outside annual leave, training and time off / planned hours."""
    days = AttendanceDay.objects.filter(employee__in=employees, date__gte=start, date__lte=end)
    planned = days.aggregate(s=Sum("planned_minutes"))["s"] or 0
    absence = days.filter(absence_type__isnull=False).exclude(
        absence_type__code__in=EXCLUDED_FROM_ABSENTEEISM).aggregate(s=Sum("absence_minutes"))["s"] or 0
    unjustified = days.filter(status=AttendanceDay.Status.ABSENT).aggregate(s=Sum("planned_minutes"))["s"] or 0
    by_unit: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for unit, p, a, s in days.values_list("employee__unit__name", "planned_minutes", "absence_minutes", "status"):
        by_unit[unit or "—"][0] += p
        by_unit[unit or "—"][1] += a + (p if s == AttendanceDay.Status.ABSENT else 0)
    rate = round(100 * (absence + unjustified) / planned, 2) if planned else 0
    return {"start": start.isoformat(), "end": end.isoformat(), "planned_hours": round(planned / 60, 1),
            "absence_hours": round((absence + unjustified) / 60, 1), "rate": rate,
            "by_unit": [{"unit": u, "rate": round(100 * v[1] / v[0], 2) if v[0] else 0} for u, v in by_unit.items()]}


def lateness(employees: QuerySet, start: dt.date, end: dt.date) -> list[dict]:
    """R03."""
    rows = (AttendanceDay.objects.filter(employee__in=employees, date__gte=start, date__lte=end, late_minutes__gt=0)
            .values("employee_id", "employee__number", "employee__last_name", "employee__first_names")
            .annotate(times=Count("id"), minutes=Sum("late_minutes")).order_by("-minutes"))
    return [{"number": r["employee__number"], "employee": f"{r['employee__last_name']} {r['employee__first_names']}",
             "times": r["times"], "minutes": r["minutes"]} for r in rows]


def balances(employees: QuerySet, on: dt.date) -> list[dict]:
    """R04."""
    out = []
    for e in employees.order_by("last_name"):
        for b in balances_of(e, on):
            out.append({"number": e.number, "employee": e.full_name, "type": b["absence_type"],
                        "earned": str(b["earned"]), "taken": str(b["taken"]), "pending": str(b["pending"]),
                        "available": str(b["available"])})
    return out


def liability(employees: QuerySet, on: dt.date) -> dict:
    """R05 — days due (the amount needs the daily salary of 32 Paie, not computed here)."""
    total = Decimal("0")
    for e in employees:
        for b in balances_of(e, on):
            if b["unit"] != AbsenceType.Unit.HOUR and b["balance"] > 0:
                total += b["balance"]
    return {"date": on.isoformat(), "days_due": str(total)}


def by_type(employees: QuerySet, start: dt.date, end: dt.date) -> list[dict]:
    """R06."""
    rows = (LeaveRequest.objects.filter(employee__in=employees, status=LeaveRequest.Status.APPROVED,
                                        starts_on__lte=end, ends_on__gte=start)
            .values("absence_type__code", "absence_type__name").annotate(n=Count("id"), days=Sum("days")))
    return [{"type": r["absence_type__code"], "name": r["absence_type__name"], "requests": r["n"],
             "days": str(r["days"]), "average": str(round(r["days"] / r["n"], 1)) if r["n"] else "0"} for r in rows]


def overtime(employees: QuerySet, start: dt.date, end: dt.date) -> list[dict]:
    """R07."""
    rows = (OvertimeEntry.objects.filter(employee__in=employees, date__gte=start, date__lte=end)
            .values("rule__code", "rule__name", "status").annotate(m=Sum("minutes")))
    return [{"rule": r["rule__code"], "name": r["rule__name"], "status": r["status"],
             "hours": round(r["m"] / 60, 1)} for r in rows]


def closing(employees: QuerySet, entity_id: int, on: dt.date) -> dict:
    """R08."""
    period = period_for(entity_id, on)
    sheets = Timesheet.objects.filter(period=period, employee__in=employees)
    return {"period": f"{period.starts_on:%Y-%m}", "status": period.status,
            "timesheets": dict(sheets.values_list("status").annotate(n=Count("id"))),
            "open_anomalies": Anomaly.objects.filter(employee__in=employees, status=Anomaly.Status.OPEN,
                                                     date__gte=period.starts_on, date__lte=period.ends_on).count()}


def approval_delay(employees: QuerySet, start: dt.date, end: dt.date) -> dict:
    """R09 — hours between submission and final decision (target < 48 h)."""
    hours = []
    for r in LeaveRequest.objects.filter(employee__in=employees, submitted_at__date__gte=start,
                                         submitted_at__date__lte=end).filter(Q(hr_at__isnull=False) |
                                                                             Q(manager_at__isnull=False)):
        decided = r.hr_at or r.manager_at
        hours.append((decided - r.submitted_at).total_seconds() / 3600)
    return {"decided": len(hours), "average_hours": round(statistics.mean(hours), 1) if hours else None,
            "median_hours": round(statistics.median(hours), 1) if hours else None}


def team_calendar(employees: QuerySet, start: dt.date, end: dt.date, user, threshold: int) -> dict:
    """R10 / F19 — absences of the team per day; confidential types shown as « Absent »."""
    from .leave import can_read_reason
    rows = []
    reqs = LeaveRequest.objects.filter(employee__in=employees, starts_on__lte=end, ends_on__gte=start, status__in=[
        LeaveRequest.Status.SUBMITTED, LeaveRequest.Status.MANAGER_APPROVED, LeaveRequest.Status.APPROVED]
    ).select_related("employee", "absence_type")
    per_day: dict[str, int] = defaultdict(int)
    for r in reqs:
        visible = can_read_reason(user, r)
        rows.append({"employee_id": str(r.employee_id), "employee": r.employee.full_name,
                     "type": r.absence_type.code if visible else "", "name": r.absence_type.name if visible else "",
                     "color": r.absence_type.color if visible else "#6b7280", "starts_on": r.starts_on.isoformat(),
                     "ends_on": r.ends_on.isoformat(), "status": r.status})
        if r.status == LeaveRequest.Status.APPROVED:
            d = max(start, r.starts_on)
            while d <= min(end, r.ends_on):
                per_day[d.isoformat()] += 1
                d += dt.timedelta(days=1)
    size = max(1, employees.count())
    conflicts = [d for d, n in per_day.items() if 100 * n / size > threshold]
    return {"employees": [{"id": str(e.pk), "name": e.full_name} for e in employees.order_by("last_name")],
            "absences": rows, "conflicts": sorted(conflicts)}
