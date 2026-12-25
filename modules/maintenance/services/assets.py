"""SD01–SD04 services: sites, locations, equipment life (A15, A16), meters (A14), parts."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.activation import ensure_enabled
from omni.core.errors import InvalidTransition
from omni.core.models import Entity, Unit
from omni.core.permissions import ensure_perm
from omni.core.sequences import next_number

from .. import events
from .. import permissions as perms
from .. import settings as conf
from ..models import (
    Equipment,
    EquipmentMove,
    EquipmentPart,
    EquipmentType,
    Location,
    Meter,
    MeterReading,
    Site,
    SparePart,
    WorkOrder,
)

ES = Equipment.Status
EQUIPMENT_FIELDS = ("name", "location_id", "parent_id", "criticality", "manufacturer", "model_ref", "serial_number",
                    "commissioned_on", "warranty_until", "replacement_value", "specs")


def _author(actor):
    return actor if getattr(actor, "is_authenticated", False) else None


def _clean(obj) -> None:
    try:
        obj.full_clean(exclude=["entity", "created_by", "updated_by"])
    except ValidationError as e:
        raise ValidationError(e.message_dict) from None


# ── Sites and locations (F01) ────────────────────────────────────────────────────────────
@transaction.atomic
def create_site(*, actor, entity_id: int, code: str, name: str, unit_id: int, address: str = "") -> Site:
    ensure_enabled("maintenance", entity_id)
    ensure_perm(actor, perms.MANAGE_ASSETS, entity_id=entity_id)
    if not Unit.objects.filter(pk=unit_id, entity_id=entity_id).exists():
        raise ValidationError({"unit_id": [_("Choose a unit of this entity.")]})
    site = Site(entity_id=entity_id, code=code, name=name, unit_id=unit_id, address=address,
                created_by=_author(actor), updated_by=_author(actor))
    _clean(site)
    site.save()
    audit.log(actor=actor, action="maintenance.site_created", obj=site, data={"name": name})
    return site


@transaction.atomic
def create_location(*, actor, site: Site, code: str, name: str, kind: str = Location.Kind.AREA,
                    parent: Location | None = None) -> Location:
    ensure_perm(actor, perms.MANAGE_ASSETS, entity_id=site.entity_id, unit_id=site.unit_id)
    if parent is not None and parent.site_id != site.id:
        raise ValidationError({"parent_id": [_("The parent location belongs to another site.")]})
    loc = Location(entity_id=site.entity_id, site=site, code=code, name=name, kind=kind, parent=parent,
                   created_by=_author(actor), updated_by=_author(actor))
    _clean(loc)
    loc.save()
    return loc


# ── Equipment (F02, A15) ─────────────────────────────────────────────────────────────────
def _validate_specs(eq_type: EquipmentType, specs: dict[str, Any]) -> dict[str, Any]:
    """T2-lite: technical fields declared by the type (type, required)."""
    errors: list[str] = []
    out: dict[str, Any] = {}
    declared = {f["code"]: f for f in eq_type.spec_fields or []}
    for code in specs:
        if code not in declared:
            errors.append(_("Unknown characteristic: %(c)s.") % {"c": code})
    for code, f in declared.items():
        value = specs.get(code)
        if value in (None, ""):
            if f.get("required"):
                errors.append(_("%(l)s is required.") % {"l": f.get("label", code)})
            continue
        try:
            kind = f.get("type", "text")
            out[code] = (str(Decimal(str(value))) if kind == "decimal" else int(value) if kind == "integer"
                         else dt.date.fromisoformat(str(value)).isoformat() if kind == "date" else str(value))
        except Exception:  # noqa: BLE001 — any parsing error is a user error
            errors.append(_("%(l)s: invalid value.") % {"l": f.get("label", code)})
    if errors:
        raise ValidationError({"specs": errors})
    return out


def _check_tree(eq: Equipment) -> None:
    """RG02, RG03 — location in the site, parent in the site, no cycle."""
    errors: dict[str, list[str]] = {}
    if eq.location_id and not Location.objects.filter(pk=eq.location_id, site_id=eq.site_id).exists():
        errors["location_id"] = [_("This location belongs to another site.")]
    if eq.parent_id:
        parent = Equipment.objects.filter(pk=eq.parent_id, entity_id=eq.entity_id).first()
        if parent is None or parent.site_id != eq.site_id:
            errors["parent_id"] = [_("The parent equipment must be on the same site.")]
        else:
            node, seen = parent, set()
            while node is not None:
                if node.pk == eq.pk or node.pk in seen:
                    errors["parent_id"] = [_("This would create a loop in the equipment tree.")]
                    break
                seen.add(node.pk)
                node = node.parent
    if errors:
        raise ValidationError(errors)


@transaction.atomic
def create_equipment(*, actor, entity_id: int, name: str, type_id, site_id, **fields: Any) -> Equipment:
    """A15 — create; code from P03 ({TYPE} = type prefix); default criticality and meter from the type."""
    ensure_enabled("maintenance", entity_id)
    site = Site.objects.filter(pk=site_id, entity_id=entity_id, is_active=True).first()
    if site is None:
        raise ValidationError({"site_id": [_("Choose an active site of this entity.")]})
    ensure_perm(actor, perms.MANAGE_ASSETS, entity_id=entity_id, unit_id=site.unit_id)
    eq_type = EquipmentType.objects.filter(pk=type_id, entity_id=entity_id, is_active=True).first()
    if eq_type is None:
        raise ValidationError({"type_id": [_("Choose an active equipment type.")]})
    unknown = set(fields) - set(EQUIPMENT_FIELDS)
    if unknown:
        raise ValidationError({f: [_("This field cannot be set.")] for f in unknown})
    eq = Equipment(entity_id=entity_id, name=name, type=eq_type, site=site, created_by=_author(actor),
                   updated_by=_author(actor), **{k: v for k, v in fields.items() if k != "specs"})
    eq.specs = _validate_specs(eq_type, fields.get("specs") or {})
    eq.criticality = eq.criticality or eq_type.default_criticality
    _check_tree(eq)
    entity = Entity.objects.get(pk=entity_id)
    eq.code = next_number(name="maintenance.equipment", pattern=conf.pattern(entity, "equipment"), entity=entity,
                          on=timezone.localdate(), reset="never", type_code=eq_type.prefix)
    _clean(eq)
    eq.save()
    if eq_type.meter_unit:
        Meter.objects.create(entity_id=entity_id, equipment=eq, name=eq_type.meter_unit, unit=eq_type.meter_unit,
                             created_by=_author(actor))
    audit.log(actor=actor, action=events.EQUIPMENT_CREATED, obj=eq, data={"code": eq.code})
    events.emit(events.EQUIPMENT_CREATED, id=str(eq.id), entity_id=entity_id, code=eq.code)
    return eq


@transaction.atomic
def update_equipment(*, actor, equipment: Equipment, changes: dict[str, Any]) -> Equipment:
    eq = Equipment.objects.select_for_update().get(pk=equipment.pk)
    ensure_perm(actor, perms.MANAGE_ASSETS, entity_id=eq.entity_id, unit_id=eq.site.unit_id)
    if eq.is_scrapped:
        raise InvalidTransition(eq.status, "update")                      # RG04
    unknown = set(changes) - set(EQUIPMENT_FIELDS) - {"location_id"}
    if unknown:
        raise ValidationError({f: [_("This field cannot be changed.")] for f in unknown})
    if "location_id" in changes and changes["location_id"] != eq.location_id:
        raise ValidationError({"location_id": [_("Use the move action to change the location.")]})
    for k, v in changes.items():
        setattr(eq, k, _validate_specs(eq.type, v) if k == "specs" else v)
    _check_tree(eq)
    _clean(eq)
    eq.updated_by = _author(actor)
    eq.save()
    audit.log(actor=actor, action="maintenance.equipment_updated", obj=eq, data={"fields": sorted(changes)})
    return eq


def _set_status(eq: Equipment, status: str, reason: str, actor) -> None:
    before = eq.status
    eq.status, eq.status_reason, eq.updated_by = status, reason, _author(actor)
    eq.save(update_fields=["status", "status_reason", "scrapped_on", "updated_by", "updated_at"])
    audit.log(actor=actor, action=events.EQUIPMENT_STATUS_CHANGED, obj=eq,
              data={"from": before, "to": status, "reason": reason})
    events.emit(events.EQUIPMENT_STATUS_CHANGED, id=str(eq.id), entity_id=eq.entity_id, status=status,
                previous=before)


@transaction.atomic
def set_equipment_status(*, actor, equipment: Equipment, status: str, reason: str = "") -> Equipment:
    """A16 — out of service (reason) or back in service; never to/from scrapped here."""
    eq = Equipment.objects.select_for_update().get(pk=equipment.pk)
    ensure_perm(actor, perms.MANAGE_ASSETS, entity_id=eq.entity_id, unit_id=eq.site.unit_id)
    if eq.is_scrapped or status not in (ES.IN_SERVICE, ES.OUT_OF_SERVICE, ES.DOWN) or status == eq.status:
        raise InvalidTransition(eq.status, f"set_{status}")
    if status != ES.IN_SERVICE and not reason.strip():
        raise ValidationError({"reason": [_("Give the reason.")]})
    _set_status(eq, status, reason.strip(), actor)
    return eq


@transaction.atomic
def scrap_equipment(*, actor, equipment: Equipment, reason: str, on: dt.date | None = None) -> Equipment:
    """A16 — scrap (final). RG05: refused while a work order is open."""
    eq = Equipment.objects.select_for_update().get(pk=equipment.pk)
    ensure_perm(actor, perms.MANAGE_ASSETS, entity_id=eq.entity_id, unit_id=eq.site.unit_id)
    if eq.is_scrapped:
        raise InvalidTransition(eq.status, "scrap")
    if not reason.strip():
        raise ValidationError({"reason": [_("Give the reason.")]})
    if eq.work_orders.filter(status__in=WorkOrder.OPEN).exists():
        raise ValidationError({"__all__": [_("Close or cancel the open work orders of this equipment first.")]})
    eq.scrapped_on = on or timezone.localdate()
    eq.plans.filter(is_active=True).update(is_active=False)
    _set_status(eq, ES.SCRAPPED, reason.strip(), actor)
    return eq


@transaction.atomic
def move_equipment(*, actor, equipment: Equipment, location: Location | None, reason: str = "") -> Equipment:
    """A16 — move to another location of the same site, traced (T4)."""
    eq = Equipment.objects.select_for_update().get(pk=equipment.pk)
    ensure_perm(actor, perms.MANAGE_ASSETS, entity_id=eq.entity_id, unit_id=eq.site.unit_id)
    if eq.is_scrapped:
        raise InvalidTransition(eq.status, "move")
    if location is not None and location.site_id != eq.site_id:
        raise ValidationError({"location_id": [_("This location belongs to another site.")]})
    EquipmentMove.objects.create(entity_id=eq.entity_id, equipment=eq, from_location_id=eq.location_id,
                                 to_location=location, reason=reason, created_by=_author(actor))
    eq.location = location
    eq.save(update_fields=["location", "updated_at"])
    events.emit(events.EQUIPMENT_MOVED, id=str(eq.id), entity_id=eq.entity_id,
                location_id=str(location.id) if location else None)
    return eq


# ── Meters (F04, A14) ────────────────────────────────────────────────────────────────────
@transaction.atomic
def record_meter_reading(*, actor, meter: Meter, value: Decimal, read_at: dt.datetime | None = None,
                         note: str = "") -> MeterReading:
    """A14 — RG04 (not on scrapped equipment), RG06 (increasing if P10). Re-evaluates the plans (RG11)."""
    meter = Meter.objects.select_for_update().select_related("equipment__site").get(pk=meter.pk)
    eq = meter.equipment
    if not (_has(actor, perms.EXECUTE, eq) or _has(actor, perms.MANAGE_ASSETS, eq)):
        ensure_perm(actor, perms.EXECUTE, entity_id=eq.entity_id, unit_id=eq.site.unit_id)
    if eq.is_scrapped:
        raise InvalidTransition(eq.status, "read_meter")
    value = Decimal(str(value))
    if value < 0:
        raise ValidationError({"value": [_("A reading cannot be negative.")]})
    if conf.strictly_increasing(eq.entity_id) and meter.last_read_at and value < meter.current_value:
        raise ValidationError({"value": [_("The reading is lower than the previous one (%(v)s).")
                                         % {"v": meter.current_value}]})
    reading = MeterReading.objects.create(entity_id=eq.entity_id, meter=meter, value=value,
                                          read_at=read_at or timezone.now(), note=note, created_by=_author(actor))
    meter.current_value, meter.last_read_at = value, reading.read_at
    meter.save(update_fields=["current_value", "last_read_at", "updated_at"])
    events.emit(events.METER_READ, id=str(meter.id), entity_id=eq.entity_id, value=str(value))
    from .work import generate_due_preventive
    transaction.on_commit(lambda: generate_due_preventive(entity_id=eq.entity_id, meter_id=meter.id))
    return reading


def _has(actor, perm: str, eq: Equipment) -> bool:
    from omni.core.permissions import has_perm
    return has_perm(actor, perm, entity_id=eq.entity_id, unit_id=eq.site.unit_id)


# ── Spare parts (F05) ────────────────────────────────────────────────────────────────────
@transaction.atomic
def create_spare_part(*, actor, entity_id: int, code: str, name: str, unit: str = "pc",
                      unit_cost: Decimal = Decimal(0)) -> SparePart:
    ensure_perm(actor, perms.MANAGE_ASSETS, entity_id=entity_id)
    part = SparePart(entity_id=entity_id, code=code, name=name, unit=unit, unit_cost=unit_cost,
                     created_by=_author(actor))
    _clean(part)
    part.save()
    return part


@transaction.atomic
def link_part(*, actor, equipment: Equipment, part: SparePart, quantity: Decimal = Decimal(1)) -> EquipmentPart:
    ensure_perm(actor, perms.MANAGE_ASSETS, entity_id=equipment.entity_id, unit_id=equipment.site.unit_id)
    if part.entity_id != equipment.entity_id:
        raise ValidationError({"part_id": [_("This part belongs to another entity.")]})
    link, _created = EquipmentPart.objects.update_or_create(
        equipment=equipment, part=part, defaults={"quantity": quantity, "entity_id": equipment.entity_id})
    return link
