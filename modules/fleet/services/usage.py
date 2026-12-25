"""F05–F07 — odometer, fuel (RG10, RG15), expenses, incidents. A driver records them for their vehicle of the day."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import ensure_enabled
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied, entity_members, has_perm

from .. import events
from .. import permissions as perms
from .. import settings as conf
from ..models import Expense, FuelEntry, Incident, OdometerReading, Vehicle
from ..selectors import is_manager, round_today
from ._common import log, required, save
from .vehicles import dec, int_or_none, manager


def managers(entity_id: int) -> list[int]:
    return [u.pk for u in entity_members(entity_id)
            if has_perm(u, perms.MANAGE, entity_id=entity_id) or has_perm(u, perms.ADMIN, entity_id=entity_id)]


def _user_of(actor, vehicle: Vehicle) -> None:
    """Managers, or the driver whose round today uses this vehicle."""
    ensure_enabled("fleet", vehicle.entity_id)
    if is_manager(actor, vehicle.entity_id):
        return
    if has_perm(actor, perms.DRIVE, entity_id=vehicle.entity_id) and round_today(actor, vehicle):
        return
    raise PermissionDenied(perms.MANAGE)


def _active(vehicle: Vehicle, action: str) -> None:
    if vehicle.status == Vehicle.Status.RETIRED:
        raise InvalidTransition(vehicle.status, action)


def record_km(vehicle: Vehicle, km: int, source: str, actor, at: dt.datetime | None = None) -> OdometerReading:
    """RG15 — the odometer never goes backwards; the vehicle keeps the last reading."""
    if km < vehicle.odometer:
        raise ValidationError({"km": [_("The odometer cannot be lower than %(n)s km.") % {"n": vehicle.odometer}]})
    r = OdometerReading.objects.create(entity_id=vehicle.entity_id, vehicle=vehicle, at=at or timezone.now(), km=km,
                                       source=source, created_by=actor if actor.is_authenticated else None)
    if km != vehicle.odometer:
        vehicle.odometer = km
        save(vehicle, actor, ["odometer"])
    return r


@transaction.atomic
def add_reading(*, actor, vehicle: Vehicle, km) -> OdometerReading:
    _user_of(actor, vehicle)
    _active(vehicle, "reading")
    km = int_or_none(km, "km")
    if km is None:
        raise ValidationError({"km": [_("Enter the odometer.")]})
    r = record_km(vehicle, km, OdometerReading.Source.MANUAL, actor)
    log(r, actor, "fleet.reading_added", plate=vehicle.plate, km=km)
    return r


def _consumption(entry: FuelEntry) -> Decimal | None:
    """RG10 — litres since the previous full tank / km driven × 100."""
    prev = (FuelEntry.objects.filter(vehicle=entry.vehicle, full_tank=True, odometer__lt=entry.odometer)
            .exclude(pk=entry.pk).order_by("-odometer").first())
    if prev is None:
        return None
    km = entry.odometer - prev.odometer
    litres = sum((f.litres for f in FuelEntry.objects.filter(vehicle=entry.vehicle, odometer__gt=prev.odometer,
                                                             odometer__lte=entry.odometer)), Decimal(0))
    return round(litres * 100 / km, 1) if km > 0 else None


def _reference(entry: FuelEntry) -> Decimal | None:
    if entry.vehicle.reference_consumption:
        return entry.vehicle.reference_consumption
    past = list(FuelEntry.objects.filter(vehicle=entry.vehicle).exclude(pk=entry.pk).exclude(consumption=None)
                .order_by("-odometer").values_list("consumption", flat=True)[:5])
    return round(sum(past) / len(past), 1) if past else None


@transaction.atomic
def add_fuel(*, actor, vehicle: Vehicle, litres, amount, odometer, on: dt.date | None = None, full_tank=True,
             station: str = "") -> FuelEntry:
    """F06 — refuel; full tank ⇒ consumption and anomaly check (N04)."""
    _user_of(actor, vehicle)
    _active(vehicle, "fuel")
    km = int_or_none(odometer, "odometer")
    if km is None:
        raise ValidationError({"odometer": [_("Enter the odometer.")]})
    record_km(vehicle, km, OdometerReading.Source.FUEL, actor)
    e = FuelEntry.objects.create(entity_id=vehicle.entity_id, vehicle=vehicle, driver=actor,
                                 on=on or timezone.localdate(), litres=dec(litres, "litres", required_=True,
                                                                           positive=True),
                                 amount=dec(amount, "amount", required_=True), odometer=km,
                                 full_tank=full_tank is True or str(full_tank).lower() in ("true", "1", "on"),
                                 station=str(station or "").strip()[:120], created_by=actor, updated_by=actor)
    if e.full_tank:
        e.consumption = _consumption(e)
        ref = _reference(e)
        if e.consumption and ref:
            e.anomaly = e.consumption > ref * (1 + Decimal(conf.anomaly_percent(vehicle.entity_id)) / 100)
        e.save(update_fields=["consumption", "anomaly"])
        if e.anomaly:
            events.emit(events.FUEL_ANOMALY, **events.payload(
                e, actor, f"/fleet/vehicles/{vehicle.pk}", recipient_ids=managers(vehicle.entity_id),
                title=_("%(p)s: consumption %(c)s L/100 km (reference %(r)s)") % {
                    "p": vehicle.plate, "c": e.consumption, "r": ref}))
    log(e, actor, "fleet.fuel_added", plate=vehicle.plate, litres=str(e.litres), anomaly=e.anomaly)
    return e


@transaction.atomic
def add_expense(*, actor, vehicle: Vehicle, kind: str, amount, on: dt.date | None = None, label: str = "") -> Expense:
    _user_of(actor, vehicle)
    _active(vehicle, "expense")
    if kind not in Expense.Kind.values:
        raise ValidationError({"kind": [_("Choose the kind of expense.")]})
    e = Expense.objects.create(entity_id=vehicle.entity_id, vehicle=vehicle, on=on or timezone.localdate(),
                               kind=kind, amount=dec(amount, "amount", required_=True, positive=True),
                               label=str(label or "").strip()[:200], created_by=actor, updated_by=actor)
    log(e, actor, "fleet.expense_added", plate=vehicle.plate, kind=kind, amount=str(e.amount))
    return e


@transaction.atomic
def report_incident(*, actor, vehicle: Vehicle, kind: str, description: str, at: dt.datetime | None = None,
                    severity: str = "minor", liability: str = "unknown", cost=None,
                    make_unavailable=False) -> Incident:
    """F07 — N07 to the fleet managers; a manager may make the vehicle unavailable at once."""
    _user_of(actor, vehicle)
    _active(vehicle, "incident")
    if kind not in Incident.Kind.values:
        raise ValidationError({"kind": [_("Choose the kind of incident.")]})
    if severity not in Incident.Severity.values:
        raise ValidationError({"severity": [_("Choose the severity.")]})
    if liability not in Incident.Liability.values:
        raise ValidationError({"liability": [_("Choose who is liable.")]})
    i = Incident.objects.create(entity_id=vehicle.entity_id, vehicle=vehicle, driver=actor, at=at or timezone.now(),
                                kind=kind, severity=severity, liability=liability,
                                description=required(description, "description", _("Describe what happened.")),
                                cost=dec(cost, "cost"), created_by=actor, updated_by=actor)
    if str(make_unavailable).lower() in ("true", "1", "on") and is_manager(actor, vehicle.entity_id) \
            and vehicle.status == Vehicle.Status.AVAILABLE:
        vehicle.status, vehicle.status_reason = Vehicle.Status.UNAVAILABLE, i.get_kind_display()
        save(vehicle, actor, ["status", "status_reason"])
    events.emit(events.INCIDENT_REPORTED, **events.payload(
        i, actor, f"/fleet/vehicles/{vehicle.pk}",
        recipient_ids=[u for u in managers(vehicle.entity_id) if u != actor.pk],
        title=_("%(p)s: %(k)s reported") % {"p": vehicle.plate, "k": i.get_kind_display()}))
    log(i, actor, "fleet.incident_reported", plate=vehicle.plate, kind=kind, severity=severity)
    return i


@transaction.atomic
def close_incident(*, actor, incident: Incident, note: str = "", cost=None) -> Incident:
    manager(actor, incident.entity_id)
    if incident.status != Incident.Status.OPEN:
        raise InvalidTransition(incident.status, Incident.Status.CLOSED)
    if cost not in (None, ""):
        incident.cost = dec(cost, "cost")
    incident.status, incident.closed_at = Incident.Status.CLOSED, timezone.now()
    incident.closing_note = str(note or "").strip()[:300]
    save(incident, actor, ["status", "closed_at", "closing_note", "cost"])
    log(incident, actor, "fleet.incident_closed")
    return incident
