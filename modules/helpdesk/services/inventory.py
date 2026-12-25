"""SD03 assets (A11–A13) and SD04 licences (A14–A16)."""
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
from omni.core.permissions import ensure_perm, entity_members, has_perm
from omni.core.sequences import next_number

from .. import events
from .. import permissions as perms
from .. import settings as conf
from ..models import Asset, AssetAssignment, AssetType, License, LicenseSeat, Software
from ..selectors import seats_used

A = Asset.Status
ASSET_FIELDS = ("name", "serial_number", "manufacturer", "model_ref", "hostname", "os", "purchase_date",
                "purchase_cost", "warranty_until", "unit_id", "location", "notes")


def _clean(obj, exclude=()) -> None:
    try:
        obj.full_clean(exclude=["entity", "created_by", "updated_by", *exclude])
    except ValidationError as e:
        raise ValidationError(e.message_dict) from None


def _member(entity_id: int, user_id: int, field: str = "user_id") -> None:
    if not entity_members(entity_id).filter(pk=user_id).exists():
        raise ValidationError({field: [_("This person holds no position in this entity.")]})


def _asset_perm(actor, a: Asset) -> None:
    ensure_perm(actor, perms.MANAGE_ASSETS, entity_id=a.entity_id, unit_id=a.unit_id)


# ── Assets ────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def create_asset(*, actor, entity_id: int, name: str, type_id, **fields: Any) -> Asset:
    """A11 — tag from P02 ({TYPE} = type prefix), RG02."""
    ensure_enabled("helpdesk", entity_id)
    ensure_perm(actor, perms.MANAGE_ASSETS, entity_id=entity_id, unit_id=fields.get("unit_id"))
    a_type = AssetType.objects.filter(pk=type_id, entity_id=entity_id, is_active=True).first()
    if a_type is None:
        raise ValidationError({"type_id": [_("Choose an active asset type.")]})
    unknown = set(fields) - set(ASSET_FIELDS)
    if unknown:
        raise ValidationError({f: [_("This field cannot be set.")] for f in unknown})
    if fields.get("unit_id") and not Unit.objects.filter(pk=fields["unit_id"], entity_id=entity_id).exists():
        raise ValidationError({"unit_id": [_("Choose a unit of this entity.")]})
    a = Asset(entity_id=entity_id, name=name, type=a_type, created_by=actor, updated_by=actor, **fields)
    entity = Entity.objects.get(pk=entity_id)
    a.tag = next_number(name="helpdesk.asset", pattern=conf.pattern(entity, "asset"), entity=entity,
                        on=timezone.localdate(), reset="never", type_code=a_type.prefix)
    _clean(a)
    a.save()
    audit.log(actor=actor, action=events.ASSET_CREATED, obj=a, data={"tag": a.tag})
    events.emit(events.ASSET_CREATED, id=str(a.id), entity_id=entity_id, tag=a.tag)
    return a


@transaction.atomic
def update_asset(*, actor, asset: Asset, changes: dict[str, Any]) -> Asset:
    a = Asset.objects.select_for_update().get(pk=asset.pk)
    _asset_perm(actor, a)
    if a.status == A.RETIRED:
        raise InvalidTransition(a.status, "update")
    unknown = set(changes) - set(ASSET_FIELDS)
    if unknown:
        raise ValidationError({f: [_("This field cannot be changed.")] for f in unknown})
    for k, v in changes.items():
        setattr(a, k, v)
    _clean(a)
    a.updated_by = actor
    a.save()
    audit.log(actor=actor, action="helpdesk.asset_updated", obj=a, data={"fields": sorted(changes)})
    return a


def _status(a: Asset, status: str, reason: str, actor) -> None:
    before = a.status
    a.status, a.status_reason, a.updated_by = status, reason, actor
    a.save(update_fields=["status", "status_reason", "holder", "retired_on", "updated_by", "updated_at"])
    audit.log(actor=actor, action=events.ASSET_STATUS_CHANGED, obj=a, data={"from": before, "to": status,
                                                                          "reason": reason})
    events.emit(events.ASSET_STATUS_CHANGED, id=str(a.id), entity_id=a.entity_id, status=status, previous=before)


def _end_assignment(a: Asset, on: dt.date) -> None:
    a.assignments.filter(returned_on__isnull=True).update(returned_on=on)


@transaction.atomic
def assign_asset(*, actor, asset: Asset, user_id: int, note: str = "", on: dt.date | None = None) -> Asset:
    """A12 — RG13: one holder at a time (a reassignment closes the previous one)."""
    a = Asset.objects.select_for_update().get(pk=asset.pk)
    _asset_perm(actor, a)
    if a.status in (A.RETIRED, A.IN_REPAIR):
        raise InvalidTransition(a.status, "assign")
    _member(a.entity_id, user_id)
    on = on or timezone.localdate()
    _end_assignment(a, on)
    AssetAssignment.objects.create(entity_id=a.entity_id, asset=a, user_id=user_id, assigned_on=on, note=note,
                                   created_by=actor)
    a.holder_id = user_id
    _status(a, A.ASSIGNED, "", actor)
    events.emit(events.ASSET_ASSIGNED, id=str(a.id), entity_id=a.entity_id, user_id=user_id)
    return a


@transaction.atomic
def return_asset(*, actor, asset: Asset, on: dt.date | None = None) -> Asset:
    a = Asset.objects.select_for_update().get(pk=asset.pk)
    _asset_perm(actor, a)
    if a.status != A.ASSIGNED:
        raise InvalidTransition(a.status, "return")
    _end_assignment(a, on or timezone.localdate())
    a.holder = None
    _status(a, A.IN_STOCK, "", actor)
    events.emit(events.ASSET_RETURNED, id=str(a.id), entity_id=a.entity_id)
    return a


@transaction.atomic
def set_asset_status(*, actor, asset: Asset, status: str, reason: str = "") -> Asset:
    """A13 — to repair (keeps the holder) or back from repair."""
    a = Asset.objects.select_for_update().get(pk=asset.pk)
    _asset_perm(actor, a)
    allowed = {A.IN_REPAIR: (A.IN_STOCK, A.ASSIGNED), A.IN_STOCK: (A.IN_REPAIR,)}
    if status not in allowed or a.status not in allowed[status]:
        raise InvalidTransition(a.status, f"set_{status}")
    if status == A.IN_STOCK and a.holder_id:
        status = A.ASSIGNED                       # back from repair to its holder
    _status(a, status, reason.strip(), actor)
    return a


@transaction.atomic
def retire_asset(*, actor, asset: Asset, reason: str, on: dt.date | None = None) -> Asset:
    """A13 — final; RG10: refused while a licence seat is assigned to it."""
    a = Asset.objects.select_for_update().get(pk=asset.pk)
    _asset_perm(actor, a)
    if a.status == A.RETIRED:
        raise InvalidTransition(a.status, "retire")
    if not (reason or "").strip():
        raise ValidationError({"reason": [_("Give the reason.")]})
    if a.license_seats.filter(released_on__isnull=True).exists():
        raise ValidationError({"__all__": [_("Release the licences installed on this asset first.")]})
    on = on or timezone.localdate()
    _end_assignment(a, on)
    a.holder, a.retired_on = None, on
    _status(a, A.RETIRED, reason.strip(), actor)
    return a


# ── Licences ──────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def create_software(*, actor, entity_id: int, name: str, publisher: str = "") -> Software:
    ensure_perm(actor, perms.MANAGE_LICENSES, entity_id=entity_id)
    sw = Software(entity_id=entity_id, name=name.strip(), publisher=publisher.strip(), created_by=actor)
    _clean(sw)
    sw.save()
    return sw


@transaction.atomic
def create_license(*, actor, software: Software, kind: str = License.Kind.PER_USER, seats: int = 1,
                   license_key: str = "", cost: Decimal | None = None, starts_on: dt.date | None = None,
                   expires_on: dt.date | None = None, vendor: str = "", notes: str = "") -> License:
    """A14."""
    ensure_perm(actor, perms.MANAGE_LICENSES, entity_id=software.entity_id)
    if starts_on and expires_on and expires_on < starts_on:
        raise ValidationError({"expires_on": [_("The end date is before the start date.")]})
    lic = License(entity_id=software.entity_id, software=software, kind=kind, seats=seats, license_key=license_key,
                  cost=cost, starts_on=starts_on, expires_on=expires_on, vendor=vendor, notes=notes,
                  created_by=actor)
    _clean(lic)
    lic.save()
    audit.log(actor=actor, action="helpdesk.license_created", obj=lic, data={"software": software.name,
                                                                             "seats": seats})
    return lic


@transaction.atomic
def assign_seat(*, actor, license: License, user_id: int | None = None, asset: Asset | None = None) -> LicenseSeat:
    """A15 — RG11 (per user → user, per device → asset), RG12 (no more seats than bought)."""
    lic = License.objects.select_for_update().get(pk=license.pk)
    ensure_perm(actor, perms.MANAGE_LICENSES, entity_id=lic.entity_id)
    K = License.Kind
    if lic.kind == K.PER_USER and (not user_id or asset is not None):
        raise ValidationError({"user_id": [_("A per-user licence is given to a person.")]})
    if lic.kind == K.PER_DEVICE and (asset is None or user_id):
        raise ValidationError({"asset_id": [_("A per-device licence is given to an asset.")]})
    if user_id:
        _member(lic.entity_id, user_id)
    if asset is not None and (asset.entity_id != lic.entity_id or asset.status == Asset.Status.RETIRED):
        raise ValidationError({"asset_id": [_("Choose an asset in use in this entity.")]})
    active = lic.seat_assignments.filter(released_on__isnull=True)
    if active.filter(user_id=user_id, asset=asset).exists():
        raise ValidationError({"__all__": [_("This seat is already given.")]})
    if lic.kind != K.SITE and seats_used(lic) >= lic.seats:
        raise ValidationError({"__all__": [_("All the seats of this licence are in use.")]})
    seat = LicenseSeat.objects.create(entity_id=lic.entity_id, license=lic, user_id=user_id, asset=asset,
                                      assigned_on=timezone.localdate(), created_by=actor)
    audit.log(actor=actor, action=events.SEAT_CHANGED, obj=lic, data={"assigned": str(seat.id)})
    events.emit(events.SEAT_CHANGED, id=str(lic.id), entity_id=lic.entity_id, used=seats_used(lic))
    return seat


@transaction.atomic
def release_seat(*, actor, seat: LicenseSeat) -> LicenseSeat:
    seat = LicenseSeat.objects.select_for_update().select_related("license").get(pk=seat.pk)
    ensure_perm(actor, perms.MANAGE_LICENSES, entity_id=seat.entity_id)
    if seat.released_on:
        raise InvalidTransition("released", "release")
    seat.released_on = timezone.localdate()
    seat.save(update_fields=["released_on", "updated_at"])
    audit.log(actor=actor, action=events.SEAT_CHANGED, obj=seat.license, data={"released": str(seat.id)})
    events.emit(events.SEAT_CHANGED, id=str(seat.license_id), entity_id=seat.entity_id,
                used=seats_used(seat.license))
    return seat


def expiring_licenses(*, today: dt.date | None = None) -> list[License]:
    """A16 — N05 on the day the licence enters the P06 window, then on its expiry day."""
    today = today or timezone.localdate()
    out = []
    for lic in License.objects.filter(expires_on__isnull=False, expires_on__gte=today).select_related("software"):
        days = conf.expiry_alert_days(lic.entity_id)
        left = (lic.expires_on - today).days
        if left not in (days, 0):
            continue
        managers = [u.pk for u in entity_members(lic.entity_id)
                    if has_perm(u, perms.MANAGE_LICENSES, entity_id=lic.entity_id)]
        events.emit(events.LICENSE_EXPIRING, id=str(lic.id), entity_id=lic.entity_id, recipient_ids=managers,
                    title=_("Licence %(s)s expires on %(d)s") % {"s": lic.software.name, "d": lic.expires_on},
                    link=f"/helpdesk/licenses?id={lic.id}")
        out.append(lic)
    return out
