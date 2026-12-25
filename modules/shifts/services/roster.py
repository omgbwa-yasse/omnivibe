"""F05–F10 — rosters and shifts: create, assign, change, cancel, generate from a cycle, copy a week, check,
publish, lock, reopen."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr import interface as hr
from modules.hr.models import Employee
from omni.core import audit
from omni.core.errors import InvalidTransition

from .. import events
from .. import permissions as perms
from ..models import Roster, RotationCycle, Shift, ShiftChange, ShiftType, Team, WorkPost
from ..settings import as_int
from .common import actor_or_none, managers_of, notify, require_entity, require_unit
from .rules import check, night_minutes

R = Roster.Status


# ── Rosters ─────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def create_roster(*, actor, entity_id: int, unit_id: int, starts_on: dt.date, ends_on: dt.date,
                  name: str = "") -> Roster:
    """F05 — RG15: at most P11 days."""
    require_unit(actor, perms.PLAN, entity_id, unit_id)
    if ends_on < starts_on:
        raise ValidationError({"ends_on": [_("The end is before the start.")]})
    if (ends_on - starts_on).days + 1 > as_int("roster.max_days", entity_id):
        raise ValidationError({"ends_on": [_("A roster covers at most %(n)s days.")
                                           % {"n": as_int("roster.max_days", entity_id)}]})
    if Roster.objects.filter(entity_id=entity_id, unit_id=unit_id, starts_on__lte=ends_on,
                             ends_on__gte=starts_on).exists():
        raise ValidationError({"starts_on": [_("Another roster of this unit covers these dates.")]})
    r = Roster.objects.create(entity_id=entity_id, unit_id=unit_id, starts_on=starts_on, ends_on=ends_on,
                              name=name[:150], created_by=actor_or_none(actor))
    audit.log(actor=actor, action="shifts.roster_created", obj=r, data={"from": str(starts_on), "to": str(ends_on)})
    return r


def _editable(roster: Roster) -> None:
    if roster.status == R.LOCKED:                                     # RG14
        raise InvalidTransition(roster.status, "change")


def _in_scope(roster: Roster, employee: Employee) -> None:
    """RG03 — unit of the roster (or a team of the unit), contract in force; RG04 checked by the caller."""
    in_unit = employee.unit_id == roster.unit_id or Team.objects.filter(
        unit_id=roster.unit_id, members__employee=employee).exists()
    if employee.entity_id != roster.entity_id or not in_unit:
        raise ValidationError({"employee": [_("This employee is not in the unit of the roster.")]})


def _times(date: dt.date, start: dt.time, end: dt.time) -> tuple[dt.datetime, dt.datetime]:
    s = timezone.make_aware(dt.datetime.combine(date, start))
    e = timezone.make_aware(dt.datetime.combine(date if end > start else date + dt.timedelta(days=1), end))
    return s, e


def _snapshot(s: Shift) -> dict:
    return {"employee_id": str(s.employee_id), "date": str(s.date), "starts_at": s.starts_at.isoformat(),
            "ends_at": s.ends_at.isoformat(), "post_id": str(s.post_id or ""), "status": s.status}


def build_shift(*, roster: Roster, employee: Employee, date: dt.date, shift_type: ShiftType | None = None,
                starts_at: dt.time | None = None, ends_at: dt.time | None = None, break_minutes: int | None = None,
                post: WorkPost | None = None, kind: str | None = None, note: str = "") -> Shift:
    if not roster.starts_on <= date <= roster.ends_on:                # RG04
        raise ValidationError({"date": [_("The date is outside the roster.")]})
    _in_scope(roster, employee)
    if not (hr.situation(employee.pk, date) or {}).get("in_force"):
        raise ValidationError({"employee": [_("No contract in force on %(d)s.") % {"d": date}]})
    if shift_type is not None and (shift_type.entity_id != roster.entity_id or not shift_type.is_active):
        raise ValidationError({"shift_type": [_("Choose an active shift type of this entity.")]})
    if post is not None and post.unit_id != roster.unit_id:
        raise ValidationError({"post": [_("This post belongs to another unit.")]})
    start = starts_at or (shift_type.starts_at if shift_type else None)
    end = ends_at or (shift_type.ends_at if shift_type else None)
    if start is None or end is None or start == end:
        raise ValidationError({"starts_at": [_("Give a shift type or a start and an end.")]})
    s_at, e_at = _times(date, start, end)
    return Shift(entity_id=roster.entity_id, roster=roster, employee=employee, date=date, shift_type=shift_type,
                 post=post, starts_at=s_at, ends_at=e_at,
                 break_minutes=break_minutes if break_minutes is not None else (
                     shift_type.break_minutes if shift_type else 0),
                 kind=kind or (shift_type.kind if shift_type else ShiftType.Kind.WORK), note=note[:300])


def _raise_blocking(blocking: list[dict]) -> None:
    if blocking:
        raise ValidationError({"__all__": [f"{b['code']} — {b['message']}" for b in blocking]})


@transaction.atomic
def add_shift(*, actor, roster: Roster, employee: Employee, date: dt.date, **kw) -> tuple[Shift, list[dict]]:
    """F06 — refused on a blocking rule, warnings returned."""
    require_unit(actor, perms.PLAN, roster.entity_id, roster.unit_id)
    _editable(roster)
    shift = build_shift(roster=roster, employee=employee, date=date, **kw)
    blocking, warnings = check(shift)
    _raise_blocking(blocking)
    shift.created_by = actor_or_none(actor)
    shift.save()
    if roster.status == R.PUBLISHED:
        _changed(actor, shift, "added", {}, _snapshot(shift), "")
    return shift, warnings


@transaction.atomic
def update_shift(*, actor, shift: Shift, reason: str = "", **kw) -> tuple[Shift, list[dict]]:
    roster = shift.roster
    require_unit(actor, perms.PLAN, roster.entity_id, roster.unit_id)
    _editable(roster)
    if shift.status != Shift.Status.PLANNED:
        raise InvalidTransition(shift.status, "change")
    if roster.status == R.PUBLISHED and not reason.strip():
        raise ValidationError({"reason": [_("A published shift is changed with a reason.")]})
    before = _snapshot(shift)
    new = build_shift(roster=roster, employee=kw.pop("employee", shift.employee), date=kw.pop("date", shift.date),
                      shift_type=kw.pop("shift_type", shift.shift_type), post=kw.pop("post", shift.post),
                      note=kw.pop("note", shift.note), **kw)
    for f in ("employee", "date", "shift_type", "post", "starts_at", "ends_at", "break_minutes", "kind", "note"):
        setattr(shift, f, getattr(new, f))
    blocking, warnings = check(shift)
    _raise_blocking(blocking)
    shift.updated_by = actor_or_none(actor)
    shift.save()
    if roster.status == R.PUBLISHED:
        _changed(actor, shift, "changed", before, _snapshot(shift), reason)
    return shift, warnings


@transaction.atomic
def cancel_shift(*, actor, shift: Shift, reason: str = "") -> Shift | None:
    """S05 — a draft shift is deleted, a published one is cancelled and traced."""
    roster = shift.roster
    if actor is not None:
        require_unit(actor, perms.PLAN, roster.entity_id, roster.unit_id)
    _editable(roster)
    if roster.status == R.DRAFT:
        shift.delete()
        return None
    if shift.status == Shift.Status.CANCELLED:
        raise InvalidTransition(shift.status, "cancel")
    if not reason.strip():
        raise ValidationError({"reason": [_("A published shift is cancelled with a reason.")]})
    before = _snapshot(shift)
    shift.status = Shift.Status.CANCELLED
    shift.save(update_fields=["status", "updated_at"])
    _changed(actor, shift, "cancelled", before, _snapshot(shift), reason)
    return shift


def _changed(actor, shift: Shift, kind: str, before: dict, after: dict, reason: str) -> None:
    """S15 / N02 — history and notification of a change made after publication."""
    ShiftChange.objects.create(entity_id=shift.entity_id, shift=shift, kind=kind, before=before, after=after,
                               reason=reason[:300], created_by=actor_or_none(actor))
    events.emit(events.CHANGED, roster_id=str(shift.roster_id), shift_id=str(shift.pk), entity_id=shift.entity_id,
                employee_id=str(shift.employee_id), kind=kind, before=before, after=after)
    notify("N02", entity_id=shift.entity_id, recipients={shift.employee.user_id or 0}, actor=actor,
           title=_("Your shift of %(d)s was changed") % {"d": shift.date}, link="/shifts")


# ── Generation and copy ─────────────────────────────────────────────────────────────────────
@transaction.atomic
def generate(*, actor, roster: Roster, team: Team, cycle: RotationCycle, post: WorkPost | None = None,
             start: dt.date | None = None, end: dt.date | None = None) -> dict:
    """F07 — each member gets the shift of the cycle day; existing shifts and blocking rules are skipped."""
    require_unit(actor, perms.PLAN, roster.entity_id, roster.unit_id)
    _editable(roster)
    if team.unit_id != roster.unit_id or cycle.entity_id != roster.entity_id:
        raise ValidationError({"team": [_("Choose a team of the roster's unit.")]})
    days = list(cycle.days.select_related("shift_type"))
    if not days:
        raise ValidationError({"cycle": [_("The cycle has no day.")]})
    start, end = max(start or roster.starts_on, roster.starts_on), min(end or roster.ends_on, roster.ends_on)
    created, skipped, refused = 0, 0, []
    for member in team.members.select_related("employee"):
        day = start
        while day <= end:
            cd = days[((day - cycle.starts_on).days + member.cycle_offset) % len(days)]
            if cd.shift_type is not None:
                if Shift.objects.filter(employee=member.employee, date=day, status=Shift.Status.PLANNED).exists():
                    skipped += 1
                else:
                    try:
                        with transaction.atomic():
                            shift = build_shift(roster=roster, employee=member.employee, date=day,
                                                shift_type=cd.shift_type, post=post)
                            blocking, _w = check(shift)
                            _raise_blocking(blocking)
                            shift.created_by = actor_or_none(actor)
                            shift.save()
                            created += 1
                    except ValidationError as exc:
                        refused.append({"employee": member.employee.full_name, "date": str(day),
                                        "error": " ".join(exc.messages)})
            day += dt.timedelta(days=1)
    audit.log(actor=actor, action="shifts.generated", obj=roster,
              data={"team": team.code, "cycle": cycle.code, "created": created, "refused": len(refused)})
    return {"created": created, "skipped": skipped, "refused": refused}


@transaction.atomic
def copy_week(*, actor, roster: Roster, source_monday: dt.date, target_monday: dt.date) -> dict:
    """F08 — copy the planned shifts of one week to another week of the same roster."""
    require_unit(actor, perms.PLAN, roster.entity_id, roster.unit_id)
    _editable(roster)
    if source_monday.weekday() or target_monday.weekday():
        raise ValidationError({"source_monday": [_("Weeks start on a Monday.")]})
    delta = target_monday - source_monday
    created, refused = 0, []
    for s in Shift.objects.filter(roster=roster, status=Shift.Status.PLANNED, date__gte=source_monday,
                                  date__lte=source_monday + dt.timedelta(days=6)).select_related("employee"):
        try:
            with transaction.atomic():
                new = build_shift(roster=roster, employee=s.employee, date=s.date + delta, shift_type=s.shift_type,
                                  starts_at=timezone.localtime(s.starts_at).time(),
                                  ends_at=timezone.localtime(s.ends_at).time(), break_minutes=s.break_minutes,
                                  post=s.post, kind=s.kind, note=s.note)
                blocking, _w = check(new)
                _raise_blocking(blocking)
                new.created_by = actor_or_none(actor)
                new.save()
                created += 1
        except ValidationError as exc:
            refused.append({"employee": s.employee.full_name, "date": str(s.date + delta),
                            "error": " ".join(exc.messages)})
    return {"created": created, "refused": refused}


# ── Checks, publication, lock ───────────────────────────────────────────────────────────────
def violations(roster: Roster) -> list[dict]:
    """F09 — every issue of the roster's planned shifts."""
    out = []
    for s in roster.shifts.filter(status=Shift.Status.PLANNED).select_related("employee", "post"):
        blocking, warnings = check(s)
        for level, items in (("blocking", blocking), ("warning", warnings)):
            out += [{"shift_id": str(s.pk), "employee": s.employee.full_name, "date": str(s.date), "level": level,
                     **i} for i in items]
    return out


@transaction.atomic
def publish(*, actor, roster: Roster) -> Roster:
    """F10 — refused while a blocking issue remains; N01 to each planned employee."""
    require_unit(actor, perms.PUBLISH, roster.entity_id, roster.unit_id)
    if roster.status != R.DRAFT:
        raise InvalidTransition(roster.status, "publish")
    blocking = [v for v in violations(roster) if v["level"] == "blocking"]
    if blocking:
        raise ValidationError({"__all__": [_("%(n)s blocking issues remain.") % {"n": len(blocking)}]})
    roster.status, roster.published_at, roster.published_by = R.PUBLISHED, timezone.now(), actor_or_none(actor)
    roster.save(update_fields=["status", "published_at", "published_by", "updated_at"])
    shifts = list(roster.shifts.filter(status=Shift.Status.PLANNED).select_related("employee"))
    audit.log(actor=actor, action="shifts.published", obj=roster, data={"shifts": len(shifts)})
    events.emit(events.PUBLISHED, roster_id=str(roster.pk), entity_id=roster.entity_id, unit_id=roster.unit_id,
                starts_on=str(roster.starts_on), ends_on=str(roster.ends_on),
                shifts=[{"shift_id": str(s.pk), **_snapshot(s), "kind": s.kind} for s in shifts])
    notify("N01", entity_id=roster.entity_id, recipients={s.employee.user_id or 0 for s in shifts}, actor=actor,
           title=_("Your schedule from %(a)s to %(b)s is published") % {"a": roster.starts_on, "b": roster.ends_on})
    return roster


def hours_by_employee(roster: Roster) -> list[dict]:
    """Planned work, on-call and night minutes per employee (payload of `shifts.locked`, report R02)."""
    rows: dict[str, dict] = {}
    for s in roster.shifts.filter(status=Shift.Status.PLANNED).select_related("employee"):
        r = rows.setdefault(str(s.employee_id), {"employee_id": str(s.employee_id), "number": s.employee.number,
                                                 "employee": s.employee.full_name, "work_minutes": 0,
                                                 "on_call_minutes": 0, "night_minutes": 0, "shifts": 0})
        r["shifts"] += 1
        if s.kind == "work":
            r["work_minutes"] += s.minutes
            r["night_minutes"] += night_minutes(s.starts_at, s.ends_at, s.entity_id)
        else:
            r["on_call_minutes"] += s.minutes
    return sorted(rows.values(), key=lambda r: r["employee"])


@transaction.atomic
def lock(*, actor, roster: Roster) -> Roster:
    """F10 — no change any more; planned hours sent to payroll (32) by `shifts.locked`."""
    require_unit(actor, perms.LOCK, roster.entity_id, roster.unit_id)
    if roster.status != R.PUBLISHED:
        raise InvalidTransition(roster.status, "lock")
    roster.status, roster.locked_at = R.LOCKED, timezone.now()
    roster.save(update_fields=["status", "locked_at", "updated_at"])
    audit.log(actor=actor, action="shifts.locked", obj=roster, data={})
    events.emit(events.LOCKED, roster_id=str(roster.pk), entity_id=roster.entity_id, unit_id=roster.unit_id,
                starts_on=str(roster.starts_on), ends_on=str(roster.ends_on), employees=hours_by_employee(roster))
    return roster


@transaction.atomic
def reopen(*, actor, roster: Roster, reason: str) -> Roster:
    require_entity(actor, perms.ADMIN, roster.entity_id)
    if roster.status != R.LOCKED:
        raise InvalidTransition(roster.status, "reopen")
    if not reason.strip():
        raise ValidationError({"reason": [_("A reason is required.")]})
    roster.status, roster.reopen_reason = R.PUBLISHED, reason[:300]
    roster.save(update_fields=["status", "reopen_reason", "updated_at"])
    audit.log(actor=actor, action="shifts.reopened", obj=roster, data={"reason": reason})
    return roster


def my_shifts(employee: Employee, start: dt.date, end: dt.date):
    """F12 — published or locked shifts of one employee."""
    return Shift.objects.filter(employee=employee, date__gte=start, date__lte=end,
                                roster__status__in=[R.PUBLISHED, R.LOCKED]).select_related(
        "shift_type", "post", "roster__unit").filter(~Q(status=Shift.Status.CANCELLED))


__all__ = ["managers_of"]
