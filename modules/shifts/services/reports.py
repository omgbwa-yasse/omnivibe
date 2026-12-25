"""F13 — coverage and reports R01–R05 on planned (not cancelled) shifts."""
from __future__ import annotations

import datetime as dt
from collections import defaultdict
from decimal import Decimal

from ..models import Requirement, Shift
from ..settings import as_decimal
from .rules import night_minutes, week_bounds


def _shifts(entity_id: int, start: dt.date, end: dt.date, unit_id: int | None = None):
    qs = Shift.objects.filter(entity_id=entity_id, date__gte=start, date__lte=end, status=Shift.Status.PLANNED)
    if unit_id:
        qs = qs.filter(roster__unit_id=unit_id)
    return qs.select_related("employee", "post", "shift_type")


def coverage(entity_id: int, start: dt.date, end: dt.date, unit_id: int | None = None) -> list[dict]:
    """R01 — per day, post and shift type: needed, planned, rate (%)."""
    reqs = Requirement.objects.filter(entity_id=entity_id).select_related("post", "shift_type")
    if unit_id:
        reqs = reqs.filter(post__unit_id=unit_id)
    planned: dict[tuple, int] = defaultdict(int)
    for s in _shifts(entity_id, start, end, unit_id).filter(post__isnull=False, shift_type__isnull=False):
        planned[(s.date, s.post_id, s.shift_type_id)] += 1
    rows, day = [], start
    while day <= end:
        for r in reqs:
            if r.weekday == day.weekday():
                n = planned[(day, r.post_id, r.shift_type_id)]
                rows.append({"date": str(day), "post": r.post.name, "shift_type": r.shift_type.code,
                             "needed": r.headcount, "planned": n,
                             "rate": round(100 * n / r.headcount) if r.headcount else 100})
        day += dt.timedelta(days=1)
    return rows


def hours(entity_id: int, start: dt.date, end: dt.date, unit_id: int | None = None) -> list[dict]:
    """R02 / R03 / R05 — work, on-call, night minutes and planned overtime (RG10: week − P04) per employee."""
    legal = int(as_decimal("work.legal_weekly_hours", entity_id) * 60)
    per: dict[str, dict] = {}
    weeks: dict[tuple, int] = defaultdict(int)
    for s in _shifts(entity_id, start, end, unit_id):
        r = per.setdefault(str(s.employee_id), {"number": s.employee.number, "employee": s.employee.full_name,
                                                "work_minutes": 0, "on_call_minutes": 0, "night_minutes": 0,
                                                "overtime_minutes": 0})
        if s.kind == "work":
            r["work_minutes"] += s.minutes
            r["night_minutes"] += night_minutes(s.starts_at, s.ends_at, entity_id)
            weeks[(str(s.employee_id), week_bounds(s.date)[0])] += s.minutes
        else:
            r["on_call_minutes"] += s.minutes
    for (emp, _monday), minutes in weeks.items():
        per[emp]["overtime_minutes"] += max(0, minutes - legal)
    return sorted(per.values(), key=lambda r: r["employee"])


def summary(entity_id: int, start: dt.date, end: dt.date, unit_id: int | None = None) -> dict:
    cov = coverage(entity_id, start, end, unit_id)
    needed = sum(r["needed"] for r in cov)
    filled = sum(min(r["planned"], r["needed"]) for r in cov)
    h = hours(entity_id, start, end, unit_id)
    return {"coverage_rate": round(100 * filled / needed) if needed else None,
            "uncovered_slots": sum(1 for r in cov if r["planned"] < r["needed"]),
            "employees": len(h), "work_hours": str(Decimal(sum(r["work_minutes"] for r in h)) / 60),
            "overtime_hours": str(Decimal(sum(r["overtime_minutes"] for r in h)) / 60)}
