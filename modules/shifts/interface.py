"""Public interface of module 78 for the other modules (32 Paie)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal


def payroll_inputs(employee_ids, start: dt.date, end: dt.date) -> dict[str, dict[str, Decimal]]:
    """Hours of locked rosters per employee: `shifts.night` (night work) and `shifts.on_call` (on-call)."""
    from .models import Roster, Shift
    from .services.rules import night_minutes
    out: dict[str, dict[str, Decimal]] = {}
    for s in Shift.objects.filter(employee_id__in=list(employee_ids), date__gte=start, date__lte=end,
                                  status=Shift.Status.PLANNED, roster__status=Roster.Status.LOCKED):
        row = out.setdefault(str(s.employee_id), {"shifts.night": Decimal("0"), "shifts.on_call": Decimal("0")})
        if s.kind == "on_call":
            row["shifts.on_call"] += Decimal(s.minutes) / 60
        else:
            row["shifts.night"] += Decimal(night_minutes(s.starts_at, s.ends_at, s.entity_id)) / 60
    return {k: {kk: vv.quantize(Decimal("0.01")) for kk, vv in v.items() if vv} for k, v in out.items()}


def work_shifts(employee, start: dt.date, end: dt.date) -> dict[dt.date, list]:
    """Days of [start, end] governed by a published or locked roster, for 33 Présences: the work shifts of the day,
    or an empty list on a rest day. A day missing from the result follows the ordinary schedule: the employee is
    not planned in any published roster covering it. On-call time is not presence."""
    from .models import Roster, Shift
    published = [Roster.Status.PUBLISHED, Roster.Status.LOCKED]
    out: dict[dt.date, list] = {}
    for first, last in Roster.objects.filter(status__in=published, starts_on__lte=end, ends_on__gte=start,
                                             shifts__employee=employee).distinct().values_list("starts_on", "ends_on"):
        day = max(first, start)
        while day <= min(last, end):
            out.setdefault(day, [])
            day += dt.timedelta(days=1)
    for s in Shift.objects.filter(employee=employee, date__gte=start, date__lte=end, kind="work",
                                  status=Shift.Status.PLANNED, roster__status__in=published).select_related(
            "shift_type").order_by("starts_at"):
        out.setdefault(s.date, []).append(s)
    return out
