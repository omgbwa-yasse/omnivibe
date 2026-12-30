"""F04 — computation of the attendance days, anomalies and proposed overtime (RG05, RG07, RG12–RG16)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from modules.hr import interface as hr
from modules.hr.models import Employee

from ..models import AbsenceType, Anomaly, AttendanceDay, LeaveRequest, OvertimeEntry, OvertimeRule, Punch
from ..settings import as_int, setting
from .schedule import minutes_from, planned

ACTIVE_LEAVE = (LeaveRequest.Status.APPROVED, LeaveRequest.Status.CANCEL_REQUESTED)


def _minutes(t: dt.datetime) -> int:
    local = timezone.localtime(t) if timezone.is_aware(t) else t
    return local.hour * 60 + local.minute


def _night_range(entity_id: int) -> tuple[int, int] | None:
    raw = str(setting("night.range", entity_id) or "")
    try:
        a, b = raw.split("-")
        h1, m1 = (int(x) for x in a.split(":"))
        h2, m2 = (int(x) for x in b.split(":"))
        return h1 * 60 + m1, h2 * 60 + m2
    except ValueError:
        return None


def _overlap(a1: int, a2: int, b1: int, b2: int) -> int:
    return max(0, min(a2, b2) - max(a1, b1))


def night_minutes(pairs: list[tuple[int, int]], rng: tuple[int, int] | None) -> int:
    """RG16 — minutes of the worked pairs (minutes from midnight of the day, may exceed 1440) in the night range."""
    if not rng:
        return 0
    start, end = rng
    windows = [(start, end)] if end > start else [(0, end), (start, 1440 + end)]
    total = 0
    for a, b in pairs:
        for w1, w2 in windows:
            total += _overlap(a, b, w1, w2) + _overlap(a, b, w1 + 1440, w2 + 1440)
    return total


def leave_minutes(employee: Employee, day: dt.date, planned_minutes: int) -> tuple[int, AbsenceType | None]:
    """Minutes of approved absence on `day` (full, half day, or hours for hourly types)."""
    req = (LeaveRequest.objects.filter(employee=employee, status__in=ACTIVE_LEAVE, starts_on__lte=day,
                                       ends_on__gte=day).select_related("absence_type").first())
    if req is None:
        return 0, None
    t = req.absence_type
    if t.unit == AbsenceType.Unit.HOUR and req.hours is not None:
        return min(planned_minutes, int(req.hours * 60)), t
    minutes = planned_minutes
    if (day == req.starts_on and req.start_afternoon) or (day == req.ends_on and req.end_morning):
        minutes = planned_minutes // 2
    return minutes, t


@transaction.atomic
def compute_day(employee: Employee, day: dt.date, *, situation: dict | None = None) -> AttendanceDay | None:
    """One day: planned (schedule, holiday, suspension), worked (punches), gaps, anomalies, overtime."""
    from .period import is_closed
    if is_closed(employee.entity_id, day):
        return AttendanceDay.objects.filter(employee=employee, date=day).first()
    sit = situation if situation is not None else hr.situation(employee.pk, day)
    if not sit or not sit.get("in_force") or (employee.hired_on and day < employee.hired_on):
        AttendanceDay.objects.filter(employee=employee, date=day).delete()
        _sync_anomalies(employee, day, set(), {})
        return None
    entity_id = employee.entity_id
    plan = planned(employee, day, Decimal(str(sit.get("weekly_hours") or 0)) or None)
    planned_minutes = plan["minutes"]
    today = timezone.localdate()
    values = {"entity_id": entity_id, "planned_minutes": planned_minutes, "worked_minutes": 0, "absence_minutes": 0,
              "late_minutes": 0, "early_minutes": 0, "overtime_minutes": 0, "night_minutes": 0,
              "absence_type": None, "is_holiday": plan["holiday"] is not None, "is_sunday": day.weekday() == 6}
    kinds: set[str] = set()
    gaps: dict[str, int] = {}

    if hr.suspended_on(employee.pk, day):
        values.update(status=AttendanceDay.Status.SUSPENDED, planned_minutes=0)
        return _save(employee, day, values, kinds, gaps)

    absence, atype = leave_minutes(employee, day, planned_minutes)
    values["absence_minutes"], values["absence_type"] = absence, atype
    due = max(0, planned_minutes - absence)

    exempt = {c.strip().upper() for c in str(setting("punch.exempt_types", entity_id) or "").split(",") if c.strip()}
    punches = list(Punch.objects.filter(employee=employee, day=day, cancelled_at__isnull=True).order_by("at"))
    rounding = max(1, as_int("compute.rounding_minutes", entity_id))
    pairs: list[tuple[int, int]] = []
    open_in: int | None = None
    for p in punches:
        m = minutes_from(day, p.at)
        if p.direction == Punch.Direction.IN:
            open_in = m if open_in is None else open_in
        elif open_in is not None:
            pairs.append((open_in, m))
            open_in = None
    incomplete = open_in is not None or (punches and punches[0].direction == Punch.Direction.OUT)
    worked = sum(b - a for a, b in pairs)
    # RG31 — one arrival and one departure: the planned break was not punched, and it is not work. Deducting it
    # never makes the day shorter than planned.
    if len(punches) == 2 and len(pairs) == 1:
        worked -= min(plan["break"], max(0, worked - planned_minutes))
    worked = (worked // rounding) * rounding

    if employee.employee_type.code.upper() in exempt:
        worked = due
    values["worked_minutes"] = worked
    values["night_minutes"] = night_minutes(pairs, _night_range(entity_id))

    tolerance = as_int("punch.late_tolerance", entity_id)
    if plan["schedule"] and plan["schedule"].late_tolerance is not None:
        tolerance = plan["schedule"].late_tolerance
    window = plan["window"]
    partial_leave = 0 < absence < planned_minutes     # half-day or hourly leave: arrival times are not checked
    if pairs and window and due and not values["is_holiday"] and not partial_leave:
        first, last = window
        if pairs[0][0] - first > tolerance:                           # RG12
            values["late_minutes"] = pairs[0][0] - first
        if last - pairs[-1][1] > tolerance:
            values["early_minutes"] = last - pairs[-1][1]
    threshold = as_int("overtime.threshold_minutes", entity_id)
    over = worked - due
    if over > threshold:
        values["overtime_minutes"] = over

    # A night shift is still running after midnight: neither absent nor missing a punch before its end.
    running = bool(plan["shifts"]) and window is not None and minutes_from(day, timezone.now()) < window[1]
    past = day < today and not running
    if day > today:
        status = AttendanceDay.Status.FUTURE
    elif incomplete:
        status = AttendanceDay.Status.INCOMPLETE
        if not running:
            kinds.add(Anomaly.Kind.MISSING_PUNCH)
    elif absence and absence >= planned_minutes and planned_minutes:
        status = AttendanceDay.Status.ABSENT_JUSTIFIED
    elif planned_minutes == 0 and not worked:
        status = AttendanceDay.Status.HOLIDAY if values["is_holiday"] else AttendanceDay.Status.REST
    elif due and not worked and past:
        status = AttendanceDay.Status.ABSENT
        kinds.add(Anomaly.Kind.ABSENT)
        gaps[Anomaly.Kind.ABSENT] = due
    else:
        status = AttendanceDay.Status.PRESENT
    existing = AttendanceDay.objects.filter(employee=employee, date=day).first()
    accepted = bool(existing and existing.late_accepted)
    if values["late_minutes"] and not accepted:
        kinds.add(Anomaly.Kind.LATE)
        gaps[Anomaly.Kind.LATE] = values["late_minutes"]
    if values["early_minutes"] and not accepted:
        kinds.add(Anomaly.Kind.EARLY)
        gaps[Anomaly.Kind.EARLY] = values["early_minutes"]
    values["status"] = status
    values["late_accepted"] = accepted
    result = _save(employee, day, values, kinds, gaps)
    _propose_overtime(employee, day, values)
    return result


def _save(employee, day, values, kinds, gaps) -> AttendanceDay:
    row, _c = AttendanceDay.objects.update_or_create(employee=employee, date=day, defaults=values)
    _sync_anomalies(employee, day, kinds, gaps)
    return row


def _sync_anomalies(employee, day, kinds: set[str], gaps: dict[str, int]) -> None:
    """Open the anomalies of the day; those no longer true are resolved by the computation."""
    for kind in kinds:
        a, created = Anomaly.objects.get_or_create(employee=employee, date=day, kind=kind,
                                                   defaults={"entity_id": employee.entity_id,
                                                             "minutes": gaps.get(kind, 0)})
        if not created and a.status == Anomaly.Status.OPEN and a.minutes != gaps.get(kind, 0):
            a.minutes = gaps.get(kind, 0)
            a.save(update_fields=["minutes", "updated_at"])
    Anomaly.objects.filter(employee=employee, date=day, status=Anomaly.Status.OPEN).exclude(kind__in=kinds).update(
        status=Anomaly.Status.RESOLVED, resolution="recomputed", resolved_at=timezone.now())


def _propose_overtime(employee: Employee, day: dt.date, values: dict) -> None:
    """F14 — split the day's overtime into the pack categories; decided rows are never touched (RG29)."""
    ot = values["overtime_minutes"]
    rules = list(OvertimeRule.objects.filter(entity_id=employee.entity_id, is_active=True))
    by_kind = {k: [r for r in rules if r.kind == k] for k in OvertimeRule.Kind.values}
    split: dict[int, int] = {}
    if ot:
        if values["is_holiday"] and by_kind["holiday"]:
            split[by_kind["holiday"][0].pk] = ot
        elif values["is_sunday"] and by_kind["sunday"]:
            split[by_kind["sunday"][0].pk] = ot
        else:
            night = min(ot, values["night_minutes"]) if by_kind["night"] else 0
            if night:
                split[by_kind["night"][0].pk] = night
            rest = ot - night
            bands = sorted(by_kind["day"], key=lambda r: r.from_weekly_hours or 0)
            if rest and bands:
                monday = day - dt.timedelta(days=day.weekday())
                before = sum(AttendanceDay.objects.filter(employee=employee, date__gte=monday, date__lt=day)
                             .values_list("worked_minutes", flat=True))
                end = before + values["worked_minutes"]
                start = end - rest
                for i, band in enumerate(bands):
                    lo = (band.from_weekly_hours or 0) * 60 if i else 0
                    hi = (bands[i + 1].from_weekly_hours or 0) * 60 if i + 1 < len(bands) else 10 ** 6
                    part = _overlap(start, end, lo, hi)
                    if part:
                        split[band.pk] = split.get(band.pk, 0) + part
    proposed = OvertimeEntry.objects.filter(employee=employee, date=day)
    decided = set(proposed.exclude(status=OvertimeEntry.Status.PROPOSED).values_list("rule_id", flat=True))
    proposed.filter(status=OvertimeEntry.Status.PROPOSED).exclude(rule_id__in=split.keys()).delete()
    for rule_id, minutes in split.items():
        if rule_id in decided:
            continue
        OvertimeEntry.objects.update_or_create(employee=employee, date=day, rule_id=rule_id,
                                               defaults={"entity_id": employee.entity_id, "minutes": minutes})


def compute_range(employee: Employee, start: dt.date, end: dt.date) -> int:
    day, n = start, 0
    while day <= end:
        compute_day(employee, day)
        day += dt.timedelta(days=1)
        n += 1
    return n


def recompute_after(employee: Employee, start: dt.date, end: dt.date | None = None) -> None:
    """Recompute from `start` to `end` (or yesterday), past days only, after the commit."""
    stop = min(end or timezone.localdate(), timezone.localdate())
    if start > stop:
        return
    transaction.on_commit(lambda: compute_range(employee, start, stop))
