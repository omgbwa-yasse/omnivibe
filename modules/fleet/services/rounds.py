"""F10 — rounds: checks RG03–RG06, composition, start and return (RG09)."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied, has_perm
from omni.core.sequences import next_number

from .. import events
from .. import permissions as perms
from .. import settings as conf
from ..models import Delivery, Driver, OdometerReading, Round, Vehicle
from ..selectors import capacity, document_problems, is_dispatcher, licence_ok, load
from ._common import log, save
from .deliveries import _dispatcher, note
from .usage import record_km
from .vehicles import int_or_none

R = Round.Status
D = Delivery.Status


def check_assignment(*, vehicle: Vehicle, driver: Driver, on: dt.date, exclude: Round | None = None) -> None:
    """RG03, RG04, RG05 — raised as field errors so the form shows them."""
    if vehicle.status != Vehicle.Status.AVAILABLE:
        raise ValidationError({"vehicle_id": [_("This vehicle is not available.")]})
    if conf.block_expired(vehicle.entity_id) and (missing := document_problems(vehicle, on)):
        raise ValidationError({"vehicle_id": [_("Documents missing or expired: %(d)s.") % {"d": ", ".join(missing)}]})
    if not driver.is_active:
        raise ValidationError({"driver_id": [_("This driver is not active.")]})
    if not licence_ok(driver, vehicle, on):
        raise ValidationError({"driver_id": [_("The driver's licence is expired or not valid for this vehicle.")]})
    others = Round.objects.filter(date=on, status__in=Round.ACTIVE).exclude(pk=getattr(exclude, "pk", None))
    if others.filter(vehicle=vehicle).exists():
        raise ValidationError({"vehicle_id": [_("This vehicle already has a round on that day.")]})
    if others.filter(driver=driver).exists():
        raise ValidationError({"driver_id": [_("This driver already has a round on that day.")]})


def check_capacity(r: Round, extra: Delivery | None = None, adding: list[Delivery] = ()) -> None:
    """RG06 — total weight and volume within the vehicle's capacity."""
    weight, volume = load(r)
    if extra is not None and extra.round_id == r.pk:
        stored = Delivery.objects.get(pk=extra.pk)
        weight += extra.weight_kg - stored.weight_kg
        volume += extra.volume_m3 - stored.volume_m3
    for d in adding:
        weight += d.weight_kg
        volume += d.volume_m3
    max_kg, max_m3 = capacity(r.vehicle)
    if max_kg and weight > max_kg:
        raise ValidationError(_("Load %(w)s kg exceeds the capacity of %(c)s kg.") % {"w": weight, "c": max_kg})
    if max_m3 and volume > max_m3:
        raise ValidationError(_("Volume %(v)s m³ exceeds the capacity of %(c)s m³.") % {"v": volume, "c": max_m3})


def _lookup(entity_id: int, vehicle_id, driver_id) -> tuple[Vehicle, Driver]:
    vehicle = Vehicle.objects.select_related("type").filter(entity_id=entity_id, pk=vehicle_id or None).first() \
        if vehicle_id else None
    if vehicle is None:
        raise ValidationError({"vehicle_id": [_("Choose a vehicle.")]})
    driver = Driver.objects.filter(entity_id=entity_id, pk=driver_id).first() if driver_id else None
    if driver is None:
        raise ValidationError({"driver_id": [_("Choose a driver.")]})
    return vehicle, driver


@transaction.atomic
def create_round(*, actor, entity_id: int, date: dt.date | None, vehicle_id, driver_id, notes: str = "",
                 delivery_ids=None) -> Round:
    """A02 — N05 to the driver."""
    _dispatcher(actor, entity_id)
    if not isinstance(date, dt.date):
        raise ValidationError({"date": [_("Choose the date of the round.")]})
    if date < timezone.localdate():
        raise ValidationError({"date": [_("The date is in the past.")]})
    vehicle, driver = _lookup(entity_id, vehicle_id, driver_id)
    check_assignment(vehicle=vehicle, driver=driver, on=date)
    from omni.core.models import Entity
    entity = Entity.objects.get(pk=entity_id)
    r = Round.objects.create(entity=entity, date=date, vehicle=vehicle, driver=driver,
                             notes=str(notes or "").strip()[:300], created_by=actor, updated_by=actor,
                             number=next_number(name="fleet_round", pattern=conf.get(entity_id, conf.ROUND_PATTERN),
                                                entity=entity, on=timezone.localdate(), reset="yearly"))
    if delivery_ids:
        add_deliveries(actor=actor, round_=r, delivery_ids=delivery_ids, notify=False)
    events.emit(events.ROUND_PLANNED, **events.payload(
        r, actor, "/fleet/my", recipient_ids=[driver.user_id] if driver.user_id != actor.pk else [],
        title=_("Round %(n)s on %(d)s with %(p)s") % {"n": r.number, "d": date.isoformat(), "p": vehicle.plate}))
    log(r, actor, "fleet.round_created", plate=vehicle.plate, driver=driver.user_id)
    return r


def _planned(actor, r: Round) -> None:
    _dispatcher(actor, r.entity_id)
    if r.status != R.PLANNED:
        raise InvalidTransition(r.status, "change")


@transaction.atomic
def add_deliveries(*, actor, round_: Round, delivery_ids, notify: bool = True) -> Round:
    """A03 — pending deliveries of the round's date (RG07), within capacity (RG06)."""
    _planned(actor, round_)
    ids = [i for i in (delivery_ids or []) if str(i).strip()]
    found = list(Delivery.objects.select_for_update().filter(entity_id=round_.entity_id, pk__in=ids))
    if not ids or len(found) != len(set(map(str, ids))):
        raise ValidationError({"delivery_ids": [_("Choose deliveries of the entity.")]})
    for d in found:
        if d.status != D.PENDING:
            raise ValidationError({"delivery_ids": [_("Delivery %(n)s is not pending.") % {"n": d.number}]})
        if d.planned_on != round_.date:
            raise ValidationError({"delivery_ids": [_("Delivery %(n)s is planned for another day.") % {
                "n": d.number}]})
    check_capacity(round_, adding=found)
    last = round_.deliveries.order_by("-sequence").values_list("sequence", flat=True).first() or 0
    for i, d in enumerate(found, start=1):
        d.round, d.status, d.sequence = round_, D.PLANNED, last + i
        save(d, actor, ["round", "status", "sequence"])
        note(d, actor, _("Added to round %(n)s.") % {"n": round_.number}, d.status)
    log(round_, actor, "fleet.round_deliveries_added", count=len(found))
    return round_


@transaction.atomic
def remove_delivery(*, actor, round_: Round, delivery: Delivery) -> Round:
    _planned(actor, round_)
    if delivery.round_id != round_.pk:
        raise ValidationError({"delivery_id": [_("This delivery is not in the round.")]})
    delivery.round, delivery.status, delivery.sequence = None, D.PENDING, 0
    save(delivery, actor, ["round", "status", "sequence"])
    note(delivery, actor, _("Removed from round %(n)s.") % {"n": round_.number}, delivery.status)
    return round_


@transaction.atomic
def reorder(*, actor, round_: Round, delivery_ids) -> Round:
    _planned(actor, round_)
    current = {str(d.pk): d for d in round_.deliveries.all()}
    ids = [str(i) for i in (delivery_ids or [])]
    if sorted(ids) != sorted(current):
        raise ValidationError({"delivery_ids": [_("Give every delivery of the round, once.")]})
    for i, pk in enumerate(ids, start=1):
        d = current[pk]
        if d.sequence != i:
            d.sequence = i
            save(d, actor, ["sequence"])
    return round_


def _driver_or_dispatcher(actor, r: Round) -> None:
    if is_dispatcher(actor, r.entity_id):
        return
    if r.driver.user_id == actor.pk and has_perm(actor, perms.DRIVE, entity_id=r.entity_id):
        return
    raise PermissionDenied(perms.DRIVE)


@transaction.atomic
def start_round(*, actor, round_: Round, start_km) -> Round:
    """A04 — RG09: deliveries go out; the checks run again (documents may have expired since planning)."""
    _driver_or_dispatcher(actor, round_)
    if round_.status != R.PLANNED:
        raise InvalidTransition(round_.status, R.IN_PROGRESS)
    if not round_.deliveries.filter(status=D.PLANNED).exists():
        raise ValidationError(_("Add at least one delivery before leaving."))
    check_assignment(vehicle=round_.vehicle, driver=round_.driver, on=round_.date, exclude=round_)
    km = int_or_none(start_km, "start_km")
    if km is None:
        raise ValidationError({"start_km": [_("Enter the odometer.")]})
    record_km(round_.vehicle, km, OdometerReading.Source.ROUND_START, actor)
    round_.status, round_.start_km, round_.started_at = R.IN_PROGRESS, km, timezone.now()
    save(round_, actor, ["status", "start_km", "started_at"])
    for d in round_.deliveries.filter(status=D.PLANNED):
        d.status = D.OUT
        save(d, actor, ["status"])
        note(d, actor, _("Out for delivery."), d.status)
    events.emit(events.ROUND_STARTED, **events.payload(round_, actor, f"/fleet/rounds/{round_.pk}"))
    log(round_, actor, "fleet.round_started", km=km)
    return round_


@transaction.atomic
def complete_round(*, actor, round_: Round, end_km, notes: str = "") -> Round:
    """A08 — RG09: no delivery still out; the vehicle's odometer is updated."""
    _driver_or_dispatcher(actor, round_)
    if round_.status != R.IN_PROGRESS:
        raise InvalidTransition(round_.status, R.COMPLETED)
    if round_.deliveries.filter(status=D.OUT).exists():
        raise ValidationError(_("Record every delivery as delivered or failed before returning."))
    km = int_or_none(end_km, "end_km")
    if km is None or km < (round_.start_km or 0):
        raise ValidationError({"end_km": [_("The return odometer cannot be lower than the departure one.")]})
    record_km(round_.vehicle, km, OdometerReading.Source.ROUND_END, actor)
    round_.status, round_.end_km, round_.completed_at = R.COMPLETED, km, timezone.now()
    if notes:
        round_.notes = str(notes).strip()[:300]
    save(round_, actor, ["status", "end_km", "completed_at", "notes"])
    events.emit(events.ROUND_COMPLETED, **events.payload(round_, actor, f"/fleet/rounds/{round_.pk}",
                                                         km=km - (round_.start_km or 0)))
    log(round_, actor, "fleet.round_completed", km=km)
    return round_


@transaction.atomic
def cancel_round(*, actor, round_: Round, reason: str = "") -> Round:
    _planned(actor, round_)
    for d in round_.deliveries.all():
        d.round, d.status, d.sequence = None, D.PENDING, 0
        save(d, actor, ["round", "status", "sequence"])
        note(d, actor, _("Round %(n)s cancelled.") % {"n": round_.number}, d.status)
    round_.status = R.CANCELLED
    round_.notes = str(reason or round_.notes).strip()[:300]
    save(round_, actor, ["status", "notes"])
    log(round_, actor, "fleet.round_cancelled", reason=reason)
    return round_
