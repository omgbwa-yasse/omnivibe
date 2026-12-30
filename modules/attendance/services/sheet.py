"""F25 — attendance sheet of a day: the line manager records arrivals and departures for a whole unit."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr import interface as hr
from omni.core import audit
from omni.core.models import Unit
from omni.core.permissions import PermissionDenied

from .. import permissions as perms
from ..models import AttendanceDay, Punch
from ..selectors import visible_employees
from .common import can, is_self
from .compute import leave_minutes
from .period import is_closed
from .punch import cancel_punch, punch
from .schedule import minutes_from, planned

LONGEST = 16 * 60
IN, OUT = Punch.Direction.IN, Punch.Direction.OUT


def _clock(minutes: int) -> str:
    return f"{minutes // 60 % 24:02d}:{minutes % 60:02d}"


def _managed(actor, entity_id: int):
    """Employees whose punches the actor may record (never through one's own file alone)."""
    qs = visible_employees(actor, perms.MANAGE_PUNCHES).filter(
        entity_id=entity_id, status__in=["probation", "active"]).select_related("unit")
    own = qs.filter(user_id=actor.pk).first()
    return qs if own is None or can(actor, perms.MANAGE_PUNCHES, own) else qs.exclude(pk=own.pk)


def _first_last(punches: list[Punch]) -> tuple[Punch | None, Punch | None]:
    """The arrival and the departure, when the day is simple enough for the sheet (one of each at most)."""
    return (next((p for p in punches if p.direction == IN), None),
            next((p for p in punches if p.direction == OUT), None))


def _simple(punches: list[Punch]) -> bool:
    directions = [p.direction for p in punches]
    return directions in ([], [IN], [OUT], [IN, OUT])


def _punches(employees, day: dt.date) -> dict:
    out: dict = {}
    for p in Punch.objects.filter(employee__in=employees, day=day, cancelled_at__isnull=True).order_by("at"):
        out.setdefault(p.employee_id, []).append(p)
    return out


def read(*, actor, entity_id: int, day: dt.date, unit_id: int | None = None) -> dict:
    """The sheet of one unit (the first one by default)."""
    managed = _managed(actor, entity_id)
    units = list(Unit.objects.filter(pk__in=managed.values("unit_id")).order_by("name").values("id", "name"))
    if not units:
        raise PermissionDenied(perms.MANAGE_PUNCHES)
    unit = unit_id if unit_id in {u["id"] for u in units} else units[0]["id"]
    closed = is_closed(entity_id, day)
    employees = list(managed.filter(unit_id=unit).order_by("last_name", "first_names"))
    punches = _punches(employees, day)
    statuses = dict(AttendanceDay.objects.filter(employee__in=employees, date=day).values_list("employee_id", "status"))
    now = minutes_from(day, timezone.now())
    rows = []
    for e in employees:
        if not (hr.situation(e.pk, day) or {}).get("in_force"):
            continue
        plan, mine = planned(e, day), punches.get(e.pk, [])
        _absence, leave = leave_minutes(e, day, plan["minutes"])
        first, last = _first_last(mine)
        window = plan["window"]
        simple = _simple(mine)
        reason = ("closed" if closed else "self" if is_self(actor, e) and not actor.is_superuser
                  else "" if simple else "several")
        rows.append({
            "employee_id": str(e.pk), "name": e.full_name, "number": e.number,
            "planned_in": _clock(window[0]) if window else "", "planned_out": _clock(window[1]) if window else "",
            "started": bool(window and window[0] <= now), "ended": bool(window and window[1] <= now),
            "shift": " + ".join(s.shift_type.name for s in plan["shifts"] or [] if s.shift_type),
            "source": "schedule" if plan["shifts"] is None else "shift",
            "holiday": plan["holiday"].name if plan["holiday"] else "",
            "on_leave": leave is not None,
            "in": _clock(minutes_from(day, first.at)) if first else "",
            "out": _clock(minutes_from(day, last.at)) if last else "",
            "punches": [{"at": _clock(minutes_from(day, p.at)), "direction": p.direction} for p in mine],
            "status": statuses.get(e.pk, ""), "locked": reason,
        })
    rows.sort(key=lambda r: not r["planned_in"])               # people expected first, then rest days
    return {"date": day.isoformat(), "unit_id": unit, "units": units, "closed": closed, "rows": rows}


def _parse(raw, field: str) -> int | None:
    if not raw:
        return None
    try:
        t = dt.time.fromisoformat(str(raw))
    except ValueError:
        raise ValidationError(_("%(v)s is not a time.") % {"v": raw}) from None
    return t.hour * 60 + t.minute


def _nearest(minutes: int, target: int | None) -> int:
    """The time typed, on the previous day, the day or the next one: the closest to what was planned."""
    if target is None:
        return minutes
    return min((minutes - 1440, minutes, minutes + 1440), key=lambda m: abs(m - target))


def _save_row(actor, employee, day: dt.date, row: dict, mine: list[Punch], note: str) -> bool:
    first, last = _first_last(mine)
    before = {IN: first, OUT: last}
    shown = {d: _clock(minutes_from(day, p.at)) if p else "" for d, p in before.items()}
    typed = {IN: str(row.get("in") or "")[:5], OUT: str(row.get("out") or "")[:5]}
    changed = [d for d in (IN, OUT) if typed[d] != shown[d]]
    if not changed:
        return False
    if not _simple(mine):
        raise ValidationError(_("Several punches this day: correct them one by one."))
    if any(before[d] for d in changed) and not note:
        raise ValidationError(_("Give a reason to change a recorded time."))
    window = planned(employee, day)["window"]
    arrival, departure = _parse(typed[IN], "in"), _parse(typed[OUT], "out")
    if arrival is not None:
        arrival = _nearest(arrival, window[0] if window else None)
    if departure is not None:
        if arrival is not None:
            departure = arrival + ((departure - arrival) % 1440)
            if not 0 < departure - arrival <= LONGEST or (
                    before[OUT] and OUT not in changed and minutes_from(day, before[OUT].at) <= arrival):
                raise ValidationError(_("Check the times: the departure must follow the arrival, within 16 hours."))
        else:
            departure = _nearest(departure, window[1] if window else None)
    wanted = {IN: arrival, OUT: departure}
    midnight = dt.datetime.combine(day, dt.time(0))
    for d in changed:
        if before[d]:
            cancel_punch(actor=actor, punch_obj=before[d], reason=note)
    for d in changed:
        if wanted[d] is None:
            continue
        at = timezone.make_aware(midnight + dt.timedelta(minutes=wanted[d]))
        if at > timezone.now():
            raise ValidationError(_("%(t)s has not happened yet.") % {"t": typed[d]})
        made = punch(actor=actor, employee=employee, at=at, direction=d, source=Punch.Source.MANUAL, day=day,
                     note=note or _("Attendance sheet"))
        if made is None:
            raise ValidationError(_("This time is already recorded for another day."))
    return True


@transaction.atomic
def save(*, actor, entity_id: int, day: dt.date, rows: list[dict], note: str = "") -> int:
    """Only the times that changed are written; one refused line refuses the whole sheet, with the names."""
    if day > timezone.localdate():
        raise ValidationError({"date": [_("The date is in the future.")]})
    ids = [str(r.get("employee_id")) for r in rows]
    employees = {str(e.pk): e for e in _managed(actor, entity_id).filter(pk__in=ids)}
    if set(ids) - set(employees):
        raise PermissionDenied(perms.MANAGE_PUNCHES)
    punches = _punches(list(employees.values()), day)
    errors: dict[str, list[str]] = {}
    saved = 0
    for row in rows:
        e = employees[str(row["employee_id"])]
        try:
            saved += _save_row(actor, e, day, row, punches.get(e.pk, []), note.strip()[:255])
        except ValidationError as exc:
            errors[e.full_name] = exc.messages
    if errors:
        raise ValidationError(errors)
    if saved:
        audit.log(actor=actor, action="attendance.sheet_saved", obj=next(iter(employees.values())),
                  data={"date": day.isoformat(), "employees": saved})
    return saved
