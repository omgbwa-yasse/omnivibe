"""A fixed asset and its maintenance equipment are one thing (same identity, linked both ways)."""

from __future__ import annotations

import logging
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction

from omni.core.activation import is_enabled
from omni.core.settings import get_setting

from .models import Link

log = logging.getLogger(__name__)
NAME = "fixed_assets_maintenance"


def _site_and_type(entity_id: int):
    from modules.maintenance.models import EquipmentType, Site

    sites = Site.objects.filter(entity_id=entity_id, is_active=True)
    types = EquipmentType.objects.filter(entity_id=entity_id, is_active=True)
    site_code, type_code = (get_setting(NAME, k, entity=entity_id) or "" for k in ("site_code", "type_code"))
    site = (sites.filter(code=site_code).first() if site_code else None) or sites.order_by("pk").first()
    etype = (types.filter(code=type_code).first() if type_code else None) or types.order_by("pk").first()
    return site, etype


@transaction.atomic
def link(*, actor, asset, equipment=None) -> Link:
    """Link an asset to an equipment, or create the equipment from the asset."""
    if existing := Link.objects.filter(asset=asset).first():
        return existing
    from modules.maintenance.services.assets import create_equipment

    if equipment is None:
        site, etype = _site_and_type(asset.entity_id)
        if site is None or etype is None:
            raise ValidationError({"__all__": ["Créez d'abord un site et un type d'équipement en maintenance."]})
        equipment = create_equipment(
            actor=actor,
            entity_id=asset.entity_id,
            name=asset.name,
            type_id=etype.pk,
            site_id=site.pk,
            serial_number=asset.serial_number or "",
            commissioned_on=getattr(asset, "in_service_date", None),
        )
    elif equipment.entity_id != asset.entity_id:
        raise ValidationError({"equipment_id": ["Choisissez un équipement de la même entité."]})
    elif Link.objects.filter(equipment=equipment).exists():
        raise ValidationError({"equipment_id": ["Cet équipement est déjà relié à une immobilisation."]})
    return Link.objects.create(entity_id=asset.entity_id, asset=asset, equipment=equipment)


def _actor(entity_id: int):
    from django.contrib.auth import get_user_model

    return get_user_model().objects.filter(is_superuser=True).order_by("pk").first()


def on_in_service(event: str, payload: dict) -> None:
    from modules.fixed_assets.models import Asset

    eid = payload.get("entity_id")
    if not eid or not is_enabled(NAME, eid) or not get_setting(NAME, "auto_create", entity=eid):
        return
    asset = Asset.objects.filter(pk=payload.get("asset_id")).first()
    if asset is None:
        return
    try:
        link(actor=asset.created_by or _actor(eid), asset=asset)
    except Exception:  # noqa: BLE001 - the asset is in service even if maintenance is not set up
        log.exception("fixed_assets_maintenance %s", asset.pk)


def on_disposed(event: str, payload: dict) -> None:
    eid = payload.get("entity_id")
    lk = Link.objects.select_related("equipment", "asset").filter(asset_id=payload.get("asset_id")).first()
    if lk is None or not is_enabled(NAME, eid) or lk.equipment.status == "scrapped":
        return
    from modules.maintenance.services.assets import scrap_equipment

    try:
        scrap_equipment(
            actor=lk.asset.updated_by or _actor(eid),
            equipment=lk.equipment,
            reason=f"Immobilisation {lk.asset.number or lk.asset.name} cédée ou mise au rebut.",
        )
    except Exception:  # noqa: BLE001
        log.exception("fixed_assets_maintenance scrap %s", lk.pk)


def summary(lk: Link) -> dict:
    from modules.maintenance.models import WorkOrder

    orders = (
        WorkOrder.objects.filter(equipment=lk.equipment)
        .prefetch_related("labor", "part_usages")
        .order_by("-created_at")
    )
    cost = sum((x.cost for o in orders for x in [*o.labor.all(), *o.part_usages.all()]), Decimal(0))
    return {
        "equipment": {
            "id": str(lk.equipment.pk),
            "code": lk.equipment.code,
            "name": lk.equipment.name,
            "status": lk.equipment.status,
            "link": f"/maintenance/equipment/{lk.equipment.pk}",
        },
        "work_orders": [
            {
                "id": str(o.pk),
                "number": getattr(o, "number", ""),
                "title": o.title,
                "status": o.status,
                "link": f"/maintenance/work-orders/{o.pk}",
            }
            for o in orders[:20]
        ],
        "work_orders_count": orders.count(),
        "maintenance_cost": format(cost, "f"),
    }
