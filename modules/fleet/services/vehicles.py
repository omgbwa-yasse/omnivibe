"""F01–F04, F08 — reference data, vehicles, drivers, documents, periodic maintenance."""
from __future__ import annotations

import calendar
import datetime as dt
import re
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import ensure_enabled
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied, entity_members

from .. import permissions as perms
from ..models import DocumentType, Driver, Energy, Expense, Round, Service, Vehicle, VehicleDocument, VehicleType, Zone
from ..selectors import is_manager
from ._common import log, required, save

REFERENCES = {"vehicle_types": VehicleType, "document_types": DocumentType, "zones": Zone}
VIN = re.compile(r"^[A-HJ-NPR-Z0-9]{17}$")


def manager(actor, entity_id: int) -> None:
    ensure_enabled("fleet", entity_id)
    if not is_manager(actor, entity_id):
        raise PermissionDenied(perms.MANAGE)


def flag(value) -> bool:
    return value is True or str(value).lower() in ("true", "1", "on", "yes")


def int_or_none(value, field: str, *, minimum: int = 0) -> int | None:
    if value in (None, ""):
        return None
    try:
        v = int(value)
    except (TypeError, ValueError):
        raise ValidationError({field: [_("Enter a whole number.")]}) from None
    if v < minimum:
        raise ValidationError({field: [_("Enter a number of at least %(n)s.") % {"n": minimum}]})
    return v


def dec(value, field: str, *, required_: bool = False, positive: bool = False) -> Decimal | None:
    if value in (None, ""):
        if required_:
            raise ValidationError({field: [_("Enter an amount.")]})
        return None
    try:
        v = Decimal(str(value).replace(",", "."))
    except InvalidOperation:
        raise ValidationError({field: [_("Enter a number.")]}) from None
    if v < 0 or (positive and v == 0):
        raise ValidationError({field: [_("Enter a positive number.")]})
    return v


def add_months(d: dt.date, months: int) -> dt.date:
    y, m = divmod(d.month - 1 + months, 12)
    y, m = d.year + y, m + 1
    return d.replace(year=y, month=m, day=min(d.day, calendar.monthrange(y, m)[1]))


# ── F01 Reference data ──────────────────────────────────────────────────────────────────────
def save_reference(*, actor, kind: str, entity_id: int, code: str, labels: dict, is_active=True,
                   **extra) -> VehicleType | DocumentType | Zone:
    model = REFERENCES.get(kind)
    if model is None:
        raise ValidationError({"kind": [_("Unknown list.")]})
    manager(actor, entity_id)
    code = required(code, "code", _("Give a code."))
    if not re.fullmatch(r"[a-z0-9_-]{1,50}", code):
        raise ValidationError({"code": [_("Use lowercase letters, digits, - and _.")]})
    if not isinstance(labels, dict) or not any(str(v).strip() for v in labels.values()):
        raise ValidationError({"labels": [_("Give a label.")]})
    obj, created = model.objects.get_or_create(entity_id=entity_id, code=code, defaults={"labels": {}})
    obj.labels = {k: str(v).strip() for k, v in labels.items() if str(v).strip()}
    obj.is_active = flag(is_active)
    if model is VehicleType:
        obj.licence_category = str(extra.get("licence_category") or "").strip().upper()[:8]
        obj.capacity_kg = int_or_none(extra.get("capacity_kg"), "capacity_kg")
        obj.capacity_m3 = dec(extra.get("capacity_m3"), "capacity_m3")
    elif model is DocumentType:
        obj.mandatory = flag(extra.get("mandatory"))
    elif model is Zone:   # add-on fleet_billing
        obj.fee = dec(extra.get("fee"), "fee") if "fee" in extra else obj.fee
        obj.fee_per_kg = dec(extra.get("fee_per_kg"), "fee_per_kg") if "fee_per_kg" in extra else obj.fee_per_kg
    obj.save()
    log(obj, actor, "fleet.reference_saved", kind=kind, code=code, created=created)
    return obj


# ── F02 Vehicles ────────────────────────────────────────────────────────────────────────────
VEHICLE_FIELDS = ("make", "model", "year", "vin", "energy", "capacity_kg", "capacity_m3", "reference_consumption",
                  "unit_id", "default_driver_id", "type_id", "plate")


def _apply_vehicle(v: Vehicle, fields: dict) -> list[str]:
    changed = []
    for k, value in fields.items():
        if k not in VEHICLE_FIELDS:
            continue
        if k == "plate":
            value = re.sub(r"\s+", " ", required(value, "plate", _("Give the registration plate."))).upper()
            if Vehicle.objects.filter(entity_id=v.entity_id, plate=value).exclude(pk=v.pk).exists():
                raise ValidationError({"plate": [_("This registration plate is already used.")]})  # RG02
        elif k == "vin":
            value = str(value or "").strip().upper()
            if value and not VIN.match(value):
                raise ValidationError({"vin": [_("A VIN has 17 letters or digits, without I, O or Q.")]})
        elif k == "year":
            value = int_or_none(value, "year", minimum=1950)
        elif k == "capacity_kg":
            value = int_or_none(value, k)
        elif k in ("capacity_m3", "reference_consumption"):
            value = dec(value, k)
        elif k == "energy":
            if value not in Energy.values:
                raise ValidationError({"energy": [_("Choose the energy.")]})
        elif k == "type_id":
            if not VehicleType.objects.filter(entity_id=v.entity_id, pk=value, is_active=True).exists():
                raise ValidationError({"type_id": [_("Choose an active vehicle type.")]})
        elif k == "unit_id":
            value = int_or_none(value, k)
            from omni.core.models import Unit
            if value and not Unit.objects.filter(entity_id=v.entity_id, pk=value).exists():
                raise ValidationError({"unit_id": [_("Choose a unit of the entity.")]})
        elif k == "default_driver_id":
            value = value or None
            if value and not Driver.objects.filter(entity_id=v.entity_id, pk=value).exists():
                raise ValidationError({"default_driver_id": [_("Choose a driver of the entity.")]})
        else:
            value = str(value or "").strip()[:60]
        setattr(v, k, value)
        changed.append(k)
    return changed


@transaction.atomic
def create_vehicle(*, actor, entity_id: int, plate: str, type_id, odometer=0, **fields) -> Vehicle:
    manager(actor, entity_id)
    v = Vehicle(entity_id=entity_id, created_by=actor, updated_by=actor)
    _apply_vehicle(v, {"plate": plate, "type_id": type_id, **fields})
    v.odometer = int_or_none(odometer, "odometer") or 0
    v.save()
    if v.odometer:
        from .usage import record_km
        record_km(v, v.odometer, "manual", actor)
    log(v, actor, "fleet.vehicle_created", plate=v.plate)
    return v


@transaction.atomic
def update_vehicle(*, actor, vehicle: Vehicle, **fields) -> Vehicle:
    manager(actor, vehicle.entity_id)
    if vehicle.status == Vehicle.Status.RETIRED:
        raise InvalidTransition(vehicle.status, "update")
    changed = _apply_vehicle(vehicle, fields)
    if changed:
        save(vehicle, actor, changed)
        log(vehicle, actor, "fleet.vehicle_updated", fields=changed)
    return vehicle


def _open_rounds(vehicle: Vehicle):
    return vehicle.rounds.filter(status__in=Round.ACTIVE)


@transaction.atomic
def set_availability(*, actor, vehicle: Vehicle, available: bool, reason: str = "") -> Vehicle:
    manager(actor, vehicle.entity_id)
    S = Vehicle.Status
    if vehicle.status == S.RETIRED:
        raise InvalidTransition(vehicle.status, "available" if available else "unavailable")
    if available:
        vehicle.status, vehicle.status_reason = S.AVAILABLE, ""
    else:
        vehicle.status = S.UNAVAILABLE
        vehicle.status_reason = required(reason, "reason", _("Say why the vehicle is unavailable."))[:300]
    save(vehicle, actor, ["status", "status_reason"])
    log(vehicle, actor, "fleet.vehicle_status", status=vehicle.status, reason=vehicle.status_reason)
    return vehicle


@transaction.atomic
def retire_vehicle(*, actor, vehicle: Vehicle, reason: str, on: dt.date | None = None) -> Vehicle:
    manager(actor, vehicle.entity_id)
    if vehicle.status == Vehicle.Status.RETIRED:
        raise InvalidTransition(vehicle.status, Vehicle.Status.RETIRED)
    if _open_rounds(vehicle).exists():  # RG13
        raise ValidationError(_("This vehicle has a planned or ongoing round."))
    vehicle.status_reason = required(reason, "reason", _("Give the reason."))[:300]
    vehicle.status, vehicle.retired_on = Vehicle.Status.RETIRED, on or timezone.localdate()
    save(vehicle, actor, ["status", "status_reason", "retired_on"])
    vehicle.services.update(is_active=False)
    log(vehicle, actor, "fleet.vehicle_retired", reason=vehicle.status_reason)
    return vehicle


# ── F03 Drivers ─────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def save_driver(*, actor, entity_id: int, user_id, licence_number: str = "", licence_categories=None,
                licence_expires_on: dt.date | None = None, phone: str = "", is_active=True) -> Driver:
    manager(actor, entity_id)
    if not user_id or not entity_members(entity_id).filter(pk=user_id).exists():
        raise ValidationError({"user_id": [_("Choose a member of the entity.")]})
    if isinstance(licence_categories, str):
        licence_categories = licence_categories.replace(";", ",").split(",")
    cats = sorted({str(c).strip().upper() for c in (licence_categories or []) if str(c).strip()})
    if any(not re.fullmatch(r"[A-Z0-9]{1,4}", c) for c in cats):
        raise ValidationError({"licence_categories": [_("Licence categories look like B, C, CE, D.")]})
    d, created = Driver.objects.get_or_create(entity_id=entity_id, user_id=user_id,
                                              defaults={"created_by": actor})
    d.licence_number = str(licence_number or "").strip()[:40]
    d.licence_categories, d.licence_expires_on = cats, licence_expires_on
    d.phone, d.is_active = str(phone or "").strip()[:40], flag(is_active)
    if d.licence_expires_on and d.licence_expires_on > timezone.localdate():
        d.last_reminder = None
    d.updated_by = actor
    d.save()
    log(d, actor, "fleet.driver_saved", created=created)
    return d


# ── F04 Documents ───────────────────────────────────────────────────────────────────────────
@transaction.atomic
def add_document(*, actor, vehicle: Vehicle, type_id, reference: str = "", issuer: str = "",
                 issued_on: dt.date | None = None, expires_on: dt.date | None = None, cost=None) -> VehicleDocument:
    manager(actor, vehicle.entity_id)
    if vehicle.status == Vehicle.Status.RETIRED:
        raise InvalidTransition(vehicle.status, "document")
    t = DocumentType.objects.filter(entity_id=vehicle.entity_id, pk=type_id, is_active=True).first()
    if t is None:
        raise ValidationError({"type_id": [_("Choose an active document type.")]})
    if issued_on and expires_on and expires_on < issued_on:
        raise ValidationError({"expires_on": [_("The expiry date is before the issue date.")]})
    d = VehicleDocument.objects.create(entity_id=vehicle.entity_id, vehicle=vehicle, type=t,
                                       reference=str(reference or "").strip()[:80],
                                       issuer=str(issuer or "").strip()[:120], issued_on=issued_on,
                                       expires_on=expires_on, cost=dec(cost, "cost"), created_by=actor,
                                       updated_by=actor)
    log(d, actor, "fleet.document_added", plate=vehicle.plate, type=t.code, expires_on=str(expires_on or ""))
    return d


# ── F08 Periodic maintenance ────────────────────────────────────────────────────────────────
def _schedule(s: Service) -> None:
    s.next_due_km = (s.last_done_km or 0) + s.interval_km if s.interval_km else None
    base = s.last_done_on or timezone.localdate()
    s.next_due_on = add_months(base, s.interval_months) if s.interval_months else None


@transaction.atomic
def save_service(*, actor, vehicle: Vehicle, label: str, interval_km=None, interval_months=None,
                 last_done_on: dt.date | None = None, last_done_km=None, service_id=None) -> Service:
    manager(actor, vehicle.entity_id)
    s = Service.objects.get(pk=service_id, vehicle=vehicle) if service_id else Service(
        entity_id=vehicle.entity_id, vehicle=vehicle, created_by=actor)
    s.label = required(label, "label", _("Give a label."))[:120]
    s.interval_km = int_or_none(interval_km, "interval_km", minimum=1)
    s.interval_months = int_or_none(interval_months, "interval_months", minimum=1)
    if not s.interval_km and not s.interval_months:
        raise ValidationError({"interval_km": [_("Give an interval in km, in months, or both.")]})
    s.last_done_on = last_done_on or s.last_done_on
    km = int_or_none(last_done_km, "last_done_km")
    s.last_done_km = km if km is not None else (s.last_done_km if s.last_done_km is not None else vehicle.odometer)
    s.is_active, s.last_reminder, s.updated_by = True, None, actor
    _schedule(s)
    s.save()
    log(s, actor, "fleet.service_saved", plate=vehicle.plate, label=s.label)
    return s


@transaction.atomic
def service_done(*, actor, service: Service, on: dt.date | None = None, km=None, cost=None) -> Service:
    """F08 — mark a maintenance as done: next due date and km, a repair expense if it cost something."""
    vehicle = service.vehicle
    manager(actor, vehicle.entity_id)
    on = on or timezone.localdate()
    km = int_or_none(km, "km")
    km = vehicle.odometer if km is None else km
    if km > vehicle.odometer:
        from .usage import record_km
        record_km(vehicle, km, "service", actor)
    service.last_done_on, service.last_done_km, service.last_reminder = on, km, None
    _schedule(service)
    save(service, actor, ["last_done_on", "last_done_km", "next_due_km", "next_due_on", "last_reminder"])
    amount = dec(cost, "cost")
    if amount:
        Expense.objects.create(entity_id=vehicle.entity_id, vehicle=vehicle, on=on, kind=Expense.Kind.REPAIR,
                               amount=amount, label=service.label, created_by=actor, updated_by=actor)
    log(service, actor, "fleet.service_done", plate=vehicle.plate, label=service.label, km=km)
    return service
