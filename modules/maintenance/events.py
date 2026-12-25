"""Events of the module, published on the Omni bus once the transaction commits.

Payloads carry `recipient_ids`, `title` and `link` when a notification is due (N01–N06):
the Notifications module turns them into messages without importing this module.
"""
from __future__ import annotations

import logging

from django.db import transaction

from omni.events import bus

logger = logging.getLogger("omni.maintenance")

EQUIPMENT_CREATED = "maintenance.equipment_created"
EQUIPMENT_STATUS_CHANGED = "maintenance.equipment_status_changed"
EQUIPMENT_MOVED = "maintenance.equipment_moved"
METER_READ = "maintenance.meter_read"
REQUEST_CREATED = "maintenance.request_created"
REQUEST_REJECTED = "maintenance.request_rejected"
WO_CREATED = "maintenance.work_order_created"
WO_PLANNED = "maintenance.work_order_planned"
WO_STARTED = "maintenance.work_order_started"
WO_HELD = "maintenance.work_order_held"
WO_COMPLETED = "maintenance.work_order_completed"
WO_VALIDATED = "maintenance.work_order_validated"
WO_REOPENED = "maintenance.work_order_reopened"
WO_CANCELLED = "maintenance.work_order_cancelled"
PREVENTIVE_GENERATED = "maintenance.preventive_generated"
WO_OVERDUE = "maintenance.work_order_overdue"
WARRANTY_EXPIRING = "maintenance.warranty_expiring"

NOTIFYING = (REQUEST_CREATED, REQUEST_REJECTED, WO_PLANNED, PREVENTIVE_GENERATED)


def emit(event: str, **payload) -> None:
    def _send() -> None:
        logger.info("event %s %s", event, payload.get("id", ""))
        bus.publish(event, payload)
    transaction.on_commit(_send)


def wo_payload(wo, actor, **extra) -> dict:
    return {"id": str(wo.id), "work_order_id": str(wo.id), "number": wo.number, "entity_id": wo.entity_id,
            "status": wo.status, "kind": wo.kind, "equipment_id": str(wo.equipment_id or ""),
            "technician_id": wo.technician_id, "actor_id": getattr(actor, "id", None),
            "link": f"/maintenance/work-orders/{wo.id}", **extra}
