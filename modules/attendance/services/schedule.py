"""SD01–SD02 — schedules, assignments and public holidays; planned time of a day (F01, F01.1, F02)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr import interface as hr
from modules.hr.models import Employee
from omni.core import audit
from omni.core.activation import is_enabled

from .. import events
from .. import permissions as perms
from ..models import Holiday, ScheduleAssignment, ScheduleSlot, WorkSchedule
from ..settings import as_decimal, pack_data
from .common import actor_or_none, require, require_entity


# ── Planned time ────────────────────────────────────────────────────────────────────────────
def weekly_minutes(schedule: WorkSchedule) -> int:
    """RG01 — average weekly minutes of the cycle."""
    if schedule.kind == WorkSchedule.Kind.FLEXIBLE and schedule.flexible_weekly_minutes:
        return schedule.flexible_weekly_minutes
    total = sum(s.minutes for s in schedule.slots.all())
    return round(total / max(1, schedule.cycle_weeks))


def schedule_of(employee: Employee, day: dt.date) -> tuple[WorkSchedule | None, bool]:
    """Schedule applicable on `day` and whether it comes from an assignment (else the entity default, RG04)."""
    a = (ScheduleAssignment.objects.filter(employee=employee, starts_on__lte=day)
         .filter(models_q_open(day)).select_related("schedule").order_by("-starts_on").first())
    if a:
        return a.schedule, True
    default = WorkSchedule.objects.filter(entity_id=employee.entity_id, is_default=True, is_active=True).first()
    return default, False


def models_q_open(day: dt.date):
    from django.db.models import Q
    return Q(ends_on__isnull=True) | Q(ends_on__gte=day)


def holiday_on(entity_id: int, day: dt.date) -> Holiday | None:
    return Holiday.objects.filter(entity_id=entity_id, date=day).first()


def slots_on(schedule: WorkSchedule, day: dt.date) -> list[ScheduleSlot]:
    week = 0
    if schedule.kind == WorkSchedule.Kind.CYCLIC and schedule.cycle_weeks > 1:
        ref = schedule.cycle_start or dt.date(2024, 1, 1)
        ref -= dt.timedelta(days=ref.weekday())
        week = ((day - dt.timedelta(days=day.weekday()) - ref).days // 7) % schedule.cycle_weeks
    return [s for s in schedule.slots.all() if s.week == week and s.weekday == day.weekday()]


def shifts_of(employee: Employee, start: dt.date, end: dt.date) -> dict[dt.date, list]:
    """RG05 — days ruled by a published roster of module 78 (empty when it is not installed or not enabled)."""
    if not is_enabled("shifts", employee.entity_id):
        return {}
    from modules.shifts.interface import work_shifts
    return work_shifts(employee, start, end)


def minutes_from(day: dt.date, at: dt.datetime) -> int:
    """Minutes between midnight of `day` and `at`, local time (above 1440 the next day)."""
    local = timezone.localtime(at).replace(tzinfo=None) if timezone.is_aware(at) else at
    return int((local - dt.datetime.combine(day, dt.time(0))).total_seconds() // 60)


def _slots_window(slots: list[ScheduleSlot]) -> tuple[int, int] | None:
    if not slots:
        return None
    first = slots[0].starts_at.hour * 60 + slots[0].starts_at.minute
    last = slots[-1].ends_at.hour * 60 + slots[-1].ends_at.minute
    return first, last if last > first else last + 1440


def planned(employee: Employee, day: dt.date, weekly_hours: Decimal | None = None) -> dict:
    """Planned time of `day` (0 on rest days and public holidays, half on half holidays).

    `window` is the expected arrival and departure, in minutes from midnight of the day. RG05: a published roster
    of module 78 replaces the schedule, its days without shift are rest days."""
    schedule, assigned = schedule_of(employee, day)
    holiday = holiday_on(employee.entity_id, day)
    shifts = shifts_of(employee, day, day).get(day)
    if shifts is not None:
        minutes = sum(s.minutes for s in shifts)
        window = (minutes_from(day, shifts[0].starts_at),
                  max(minutes_from(day, s.ends_at) for s in shifts)) if shifts else None
        if holiday:
            minutes = minutes // 2 if holiday.half_day else 0
        return {"minutes": minutes, "window": window, "holiday": holiday, "schedule": schedule, "shifts": shifts,
                "break": sum(s.break_minutes for s in shifts)}
    if schedule is None:
        return {"minutes": 0, "window": None, "holiday": None, "schedule": None, "shifts": None,
                "break": 0}
    slots = slots_on(schedule, day)
    minutes = sum(s.minutes for s in slots)
    if not assigned and weekly_hours and minutes:        # RG04: default schedule adjusted to the contract
        week = weekly_minutes(schedule)
        if week:
            minutes = round(minutes * float(weekly_hours) * 60 / week)
    if holiday:
        minutes = minutes // 2 if holiday.half_day else 0
    return {"minutes": minutes, "window": _slots_window(slots), "holiday": holiday, "schedule": schedule,
            "shifts": None, "break": sum(s.break_minutes for s in slots)}


# ── Schedules ───────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def save_schedule(*, actor, entity_id: int, data: dict, slots: list[dict],
                  schedule: WorkSchedule | None = None) -> tuple[WorkSchedule, list[str]]:
    """F01 — RG01, RG02 (one rest day), RG06 (a used schedule changes through a new version)."""
    require_entity(actor, perms.MANAGE_REFERENCE, entity_id)
    if schedule is not None and schedule.assignments.exists() and slots:
        raise ValidationError({"__all__": [_("This schedule is assigned: duplicate it to change its slots.")]})
    s = schedule or WorkSchedule(entity_id=entity_id, created_by=actor_or_none(actor))
    for k, v in data.items():
        setattr(s, k, v)
    s.updated_by = actor_or_none(actor)
    s.full_clean()
    weeks = max(1, s.cycle_weeks)
    if slots or schedule is None:
        worked = {(int(x.get("week", 0)), int(x["weekday"])) for x in slots}
        for w in range(weeks):
            if len({d for (wk, d) in worked if wk == w}) >= 7:
                raise ValidationError({"slots": [_("Each week needs at least one rest day (RG02).")]})
    s.save()
    if s.is_default:
        WorkSchedule.objects.filter(entity_id=entity_id, is_default=True).exclude(pk=s.pk).update(is_default=False)
    if slots or schedule is None:
        s.slots.all().delete()
        for x in slots:
            slot = ScheduleSlot(schedule=s, week=int(x.get("week", 0)), weekday=int(x["weekday"]),
                                starts_at=_time(x["starts_at"]), ends_at=_time(x["ends_at"]),
                                break_minutes=int(x.get("break_minutes") or 0))
            if slot.week >= weeks:
                raise ValidationError({"slots": [_("Week outside the cycle.")]})
            slot.save()
    warnings = []
    legal = as_decimal("work.legal_weekly_hours", entity_id)
    if legal and weekly_minutes(s) > legal * 60:
        warnings.append(_("Weekly duration above the legal duration (%(h)s h).") % {"h": legal})
    audit.log(actor=actor, action="attendance.schedule_saved", obj=s, data={"slots": len(slots)})
    return s, warnings


def _time(v) -> dt.time:
    return v if isinstance(v, dt.time) else dt.time.fromisoformat(str(v))


@transaction.atomic
def assign_schedule(*, actor, employee: Employee, schedule: WorkSchedule, starts_on: dt.date,
                    ends_on: dt.date | None = None) -> ScheduleAssignment:
    """F01.1 — RG03: the new assignment closes the one in force."""
    require(actor, perms.MANAGE_PUNCHES, employee)
    if schedule.entity_id != employee.entity_id or not schedule.is_active:
        raise ValidationError({"schedule": [_("Choose an active schedule of this entity.")]})
    if ends_on and ends_on < starts_on:
        raise ValidationError({"ends_on": [_("The end is before the start.")]})
    ScheduleAssignment.objects.filter(employee=employee, starts_on__gte=starts_on).delete()
    ScheduleAssignment.objects.filter(employee=employee, starts_on__lt=starts_on).filter(
        models_q_open(starts_on)).update(ends_on=starts_on - dt.timedelta(days=1))
    a = ScheduleAssignment.objects.create(entity_id=employee.entity_id, employee=employee, schedule=schedule,
                                          starts_on=starts_on, ends_on=ends_on, created_by=actor_or_none(actor))
    audit.log(actor=actor, action="attendance.schedule_assigned", obj=employee, data={"schedule": schedule.code})
    from .compute import recompute_after
    recompute_after(employee, starts_on)
    return a


# ── Public holidays ─────────────────────────────────────────────────────────────────────────
@transaction.atomic
def save_holiday(*, actor, entity_id: int, date: dt.date, name: str, paid: bool = True,
                 half_day: bool = False) -> Holiday:
    """F02 — RG07; refused in a closed period."""
    require_entity(actor, perms.MANAGE_REFERENCE, entity_id)
    from .period import is_closed
    if is_closed(entity_id, date):
        raise ValidationError({"date": [_("This period is closed.")]})
    h, _c = Holiday.objects.update_or_create(entity_id=entity_id, date=date,
                                             defaults={"name": name, "paid": paid, "half_day": half_day})
    audit.log(actor=actor, action="attendance.holiday_saved", obj=h, data={"date": str(date)})
    events.emit(events.HOLIDAY_CHANGED, entity_id=entity_id, date=str(date), name=name)
    return h


@transaction.atomic
def delete_holiday(*, actor, holiday: Holiday) -> None:
    require_entity(actor, perms.MANAGE_REFERENCE, holiday.entity_id)
    from .period import is_closed
    if is_closed(holiday.entity_id, holiday.date):
        raise ValidationError({"__all__": [_("This period is closed.")]})
    events.emit(events.HOLIDAY_CHANGED, entity_id=holiday.entity_id, date=str(holiday.date), removed=True)
    holiday.delete()


def generate_holidays(entity_id: int, year: int) -> int:
    """F02 / F23 — fixed holidays of the pack for `year` (idempotent: an existing date is kept)."""
    data = pack_data(entity_id)
    created = 0
    for month, day, name in getattr(data, "FIXED_HOLIDAYS", []) if data else []:
        _h, was = Holiday.objects.get_or_create(entity_id=entity_id, date=dt.date(year, month, day),
                                                defaults={"name": name, "from_pack": True})
        created += int(was)
    return created


def employees_on(entity_id: int, day: dt.date):
    return hr.working_employees(entity_id, day)
