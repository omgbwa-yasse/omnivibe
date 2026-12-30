"""F03 — punches (RG09–RG11); F05 — anomalies and corrections (RG17, SoD1)."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr import interface as hr
from modules.hr.models import Employee
from omni.core import audit
from omni.core.errors import InvalidTransition

from .. import events
from .. import permissions as perms
from ..models import Anomaly, AttendanceDay, Correction, Punch
from ..settings import as_int
from .common import actor_or_none, ensure_open, is_self, not_self, require
from .schedule import shifts_of


def _shift_day(employee: Employee, at: dt.datetime, direction: str, local: dt.date) -> dt.date | None:
    """RG05 — with a published roster of module 78, a punch belongs to the day its shift starts: an arrival at
    23:50 for a shift at midnight, a departure at 06:00 after a night. None: the ordinary rule applies."""
    near = [s for shifts in shifts_of(employee, local - dt.timedelta(days=1), local + dt.timedelta(days=1)).values()
            for s in shifts]
    if direction == Punch.Direction.IN:
        near = [s for s in near if s.starts_at - dt.timedelta(hours=3) <= at < s.ends_at]
        return min(near, key=lambda s: abs(s.starts_at - at)).date if near else None
    near = [s for s in near if s.starts_at < at <= s.ends_at + dt.timedelta(hours=6)]
    if not near:
        return None
    last = Punch.objects.filter(employee=employee, cancelled_at__isnull=True, at__lt=at).order_by("at").last()
    if last and last.direction == Punch.Direction.IN and at - last.at < dt.timedelta(hours=16):
        return last.day
    return min(near, key=lambda s: abs(s.ends_at - at)).date


def _day_of(employee: Employee, at: dt.datetime, direction: str) -> dt.date:
    """A night out before noon belongs to the previous day when that day has an open entry."""
    local = timezone.localtime(at).date() if timezone.is_aware(at) else at.date()
    if (day := _shift_day(employee, at, direction, local)) is not None:
        return day
    if direction == Punch.Direction.OUT and (timezone.localtime(at) if timezone.is_aware(at) else at).hour < 12:
        prev = local - dt.timedelta(days=1)
        last = Punch.objects.filter(employee=employee, day=prev, cancelled_at__isnull=True).order_by("at").last()
        if last and last.direction == Punch.Direction.IN and not Punch.objects.filter(
                employee=employee, day=local, cancelled_at__isnull=True).exists():
            return prev
    return local


@transaction.atomic
def punch(*, actor, employee: Employee, at: dt.datetime | None = None, direction: str = "",
          source: str = Punch.Source.WEB, note: str = "", system: bool = False,
          day: dt.date | None = None) -> Punch | None:
    """F03 — the server time is kept for a web punch; any other entry needs a reason (RG10).
    `day` is given by the attendance sheet, which already knows the day it fills."""
    own = is_self(actor, employee) and source == Punch.Source.WEB and at is None
    if not own:
        require(actor, perms.MANAGE_PUNCHES, employee, system=system)
        not_self(actor, employee, "SoD1")
        if source in (Punch.Source.MANUAL,) and not note.strip():
            raise ValidationError({"note": [_("A manual punch needs a reason.")]})
    else:
        require(actor, perms.VIEW, employee, allow_self=True)
    at = at or timezone.now()
    if timezone.is_naive(at):
        at = timezone.make_aware(at)
    if not hr.situation(employee.pk, timezone.localtime(at).date()).get("in_force"):
        raise ValidationError({"__all__": [_("No contract in force for this day.")]})
    last = Punch.objects.filter(employee=employee, cancelled_at__isnull=True, at__lte=at).order_by("at").last()
    if not direction:
        direction = Punch.Direction.OUT if last and last.direction == Punch.Direction.IN and \
            at - last.at < dt.timedelta(hours=16) else Punch.Direction.IN
    if direction not in Punch.Direction.values:
        raise ValidationError({"direction": [_("In or out.")]})
    day = (None if own else day) or _day_of(employee, at, direction)
    ensure_open(employee, day)
    window = dt.timedelta(minutes=as_int("punch.duplicate_minutes", employee.entity_id))
    if Punch.objects.filter(employee=employee, cancelled_at__isnull=True, direction=direction,
                            at__gte=at - window, at__lte=at + window).exists():
        return None                                                    # RG09
    p = Punch.objects.create(entity_id=employee.entity_id, employee=employee, at=at, day=day, direction=direction,
                             source=source, note=note, created_by=actor_or_none(actor))
    if source != Punch.Source.WEB or not own:
        Correction.objects.create(entity_id=employee.entity_id, employee=employee, date=day, kind="punch_added",
                                  after={"at": at.isoformat(), "direction": direction, "source": source},
                                  reason=note or source, created_by=actor_or_none(actor))
    from .compute import compute_day
    transaction.on_commit(lambda: compute_day(employee, day))
    events.emit(events.PUNCHED, employee_id=str(employee.pk), entity_id=employee.entity_id, day=str(day),
                direction=direction, source=source)
    return p


@transaction.atomic
def cancel_punch(*, actor, punch_obj: Punch, reason: str) -> Punch:
    require(actor, perms.CORRECT, punch_obj.employee)
    not_self(actor, punch_obj.employee, "SoD1")
    if punch_obj.cancelled_at:
        raise InvalidTransition("cancelled", "cancel")
    if not reason.strip():
        raise ValidationError({"reason": [_("A reason is required.")]})
    ensure_open(punch_obj.employee, punch_obj.day)
    punch_obj.cancelled_at, punch_obj.cancel_reason = timezone.now(), reason
    punch_obj.save(update_fields=["cancelled_at", "cancel_reason", "updated_at"])
    Correction.objects.create(entity_id=punch_obj.entity_id, employee=punch_obj.employee, date=punch_obj.day,
                              kind="punch_cancelled", before={"at": punch_obj.at.isoformat(),
                                                              "direction": punch_obj.direction},
                              reason=reason, created_by=actor_or_none(actor))
    from .compute import compute_day
    employee, day = punch_obj.employee, punch_obj.day
    transaction.on_commit(lambda: compute_day(employee, day))
    return punch_obj


@transaction.atomic
def settle_anomaly(*, actor, anomaly: Anomaly, action: str, reason: str = "", at: dt.datetime | None = None,
                   direction: str = "") -> Anomaly:
    """F05 — add_punch | accept | dismiss. Every settlement is traced (RG17); SoD1."""
    employee = anomaly.employee
    require(actor, perms.CORRECT, employee)
    not_self(actor, employee, "SoD1")
    if anomaly.status != Anomaly.Status.OPEN:
        raise InvalidTransition(anomaly.status, action)
    ensure_open(employee, anomaly.date)
    if not reason.strip():
        raise ValidationError({"reason": [_("A reason is required.")]})
    if action == "add_punch":
        if at is None:
            raise ValidationError({"at": [_("Give the time of the missing punch.")]})
        punch(actor=actor, employee=employee, at=at, direction=direction, source=Punch.Source.MANUAL, note=reason)
        return anomaly
    day = AttendanceDay.objects.filter(employee=employee, date=anomaly.date).first()
    if action == "accept" and anomaly.kind in (Anomaly.Kind.LATE, Anomaly.Kind.EARLY) and day:
        day.late_accepted = True
        day.save(update_fields=["late_accepted", "updated_at"])
    elif action not in ("accept", "dismiss"):
        raise ValidationError({"action": [_("Unknown action.")]})
    before = {"status": anomaly.status}
    anomaly.status = Anomaly.Status.RESOLVED if action == "accept" else Anomaly.Status.DISMISSED
    anomaly.resolution, anomaly.resolved_by, anomaly.resolved_at = reason, actor_or_none(actor), timezone.now()
    anomaly.save(update_fields=["status", "resolution", "resolved_by", "resolved_at", "updated_at"])
    Correction.objects.create(entity_id=anomaly.entity_id, employee=employee, date=anomaly.date,
                              kind=f"anomaly_{action}", before=before, after={"status": anomaly.status,
                                                                              "kind": anomaly.kind},
                              reason=reason, created_by=actor_or_none(actor))
    audit.log(actor=actor, action="attendance.anomaly_settled", obj=employee,
              data={"date": str(anomaly.date), "kind": anomaly.kind, "action": action})
    return anomaly
