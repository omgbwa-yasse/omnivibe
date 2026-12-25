"""Hazards tied to equipment become maintenance work orders."""

from __future__ import annotations

import logging

from django.core.exceptions import ValidationError
from django.db import transaction

from omni.core.activation import is_enabled
from omni.core.settings import get_setting

from .models import HazardEquipment

log = logging.getLogger(__name__)
NAME = "ohs_maintenance"


@transaction.atomic
def order_for_hazard(*, actor, hazard, equipment_id=None, priority: str = "high", title: str = "") -> dict:
    from modules.maintenance.models import Equipment
    from modules.maintenance.services.work import create_work_order

    if not is_enabled(NAME, hazard.entity_id):
        raise ValidationError({"__all__": ["L'add-on Dangers et maintenance n'est pas activé."]})
    link = HazardEquipment.objects.filter(hazard=hazard).first()
    if equipment_id:
        eq = Equipment.objects.filter(pk=equipment_id, entity_id=hazard.entity_id).first()
        if eq is None:
            raise ValidationError({"equipment_id": ["Choisissez un équipement de cette entité."]})
        link, _ = HazardEquipment.objects.update_or_create(
            hazard=hazard, defaults={"entity_id": hazard.entity_id, "equipment": eq}
        )
    if link is None:
        raise ValidationError({"equipment_id": ["Choisissez l'équipement concerné."]})
    wo = create_work_order(
        actor=actor,
        entity_id=hazard.entity_id,
        equipment_id=link.equipment_id,
        priority=priority,
        title=(title or f"Danger : {hazard.activity}")[:200],
        description=f"{hazard.description}\n\nMesures existantes : {hazard.existing_measures or '—'}"
        f"\n\n(Document unique, danger {hazard.pk})",
    )
    link.work_order_ids = [*link.work_order_ids, str(wo.pk)]
    link.save(update_fields=["work_order_ids"])
    return {"id": str(wo.pk), "number": getattr(wo, "number", ""), "link": f"/maintenance/work-orders/{wo.pk}"}


def on_incident(event: str, payload: dict) -> None:
    from modules.ohs.models import Incident

    eid = payload.get("entity_id")
    if not eid or not is_enabled(NAME, eid) or not get_setting(NAME, "order_on_incident", entity=eid):
        return
    i = Incident.objects.select_related("hazard").filter(pk=payload.get("incident_id")).first()
    if i is None or i.hazard_id is None or not HazardEquipment.objects.filter(hazard_id=i.hazard_id).exists():
        return
    try:
        order_for_hazard(
            actor=i.reported_by, hazard=i.hazard, priority="urgent", title=f"Incident {i.number} : {i.title}"
        )
    except Exception:  # noqa: BLE001 - the incident is recorded even if maintenance refuses
        log.exception("ohs_maintenance incident %s", i.pk)


def rows(entity_id: int) -> list[dict]:
    from modules.ohs.models import Hazard

    links = {h.hazard_id: h for h in HazardEquipment.objects.filter(entity_id=entity_id).select_related("equipment")}
    out = []
    for h in Hazard.objects.filter(entity_id=entity_id).select_related("site", "category").order_by("site__name"):
        lk = links.get(h.pk)
        out.append(
            {
                "id": str(h.pk),
                "activity": h.activity,
                "description": h.description[:200],
                "site": h.site.name,
                "category": str(h.category),
                "status": h.status,
                "equipment": {"id": str(lk.equipment.pk), "name": lk.equipment.name, "code": lk.equipment.code}
                if lk
                else None,
                "work_orders": len(lk.work_order_ids) if lk else 0,
            }
        )
    return out
