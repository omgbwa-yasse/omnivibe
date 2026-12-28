"""AI tools of module 35 (registry: omni/ai_tools.py). Read only, filtered by the user's rights."""
from __future__ import annotations

from django.utils import timezone

from omni.ai_tools import Tool, register

from modules.maintenance import selectors
from modules.maintenance.models import WorkOrder


def maintenance_open_work_orders(*, user, entity_id: int, overdue_only: bool = False) -> dict:
    qs = selectors.visible_work_orders(user).filter(entity_id=entity_id, status__in=WorkOrder.OPEN)
    if overdue_only:
        qs = qs.filter(due_on__lt=timezone.localdate())
    qs = qs.select_related("equipment", "technician").order_by("due_on")[:20]
    return {"work_orders": [{"number": w.number, "title": w.title, "status": w.status, "priority": w.priority,
                             "due_on": w.due_on.isoformat() if w.due_on else None,
                             "equipment": w.equipment.name if w.equipment_id else None,
                             "technician": w.technician.get_username() if w.technician_id else None,
                             "link": f"/maintenance/work-orders/{w.pk}"} for w in qs]}


def maintenance_find_equipment(*, user, entity_id: int, query: str) -> dict:
    qs = selectors.visible_equipment(user).filter(entity_id=entity_id)
    qs = (qs.filter(name__icontains=query) | qs.filter(code__icontains=query)).select_related("site")[:10]
    return {"equipment": [{"code": e.code, "name": e.name, "status": e.status, "site": e.site.name,
                           "warranty_until": e.warranty_until.isoformat() if e.warranty_until else None,
                           "link": f"/maintenance/equipment/{e.pk}"} for e in qs]}


def register_tools() -> None:
    register(Tool(name="maintenance_open_work_orders", module="maintenance", access="read",
                  description="Open maintenance work orders of the entity, optionally only the overdue ones.",
                  parameters={"type": "object", "properties": {"overdue_only": {"type": "boolean"}}},
                  handler=maintenance_open_work_orders))
    register(Tool(name="maintenance_find_equipment", module="maintenance", access="read",
                  description="Find equipment by name or code, with its status, site and warranty.",
                  parameters={"type": "object", "properties": {"query": {"type": "string"}},
                              "required": ["query"]},
                  handler=maintenance_find_equipment))
