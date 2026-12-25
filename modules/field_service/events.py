"""Events of module 77, published after commit. `recipient_ids`, `title`, `link` feed Notifications."""
from __future__ import annotations

from django.db import transaction

from omni.events import bus

REQUESTED = "field_service.intervention_requested"
SCHEDULED = "field_service.intervention_scheduled"
STARTED = "field_service.intervention_started"
DONE = "field_service.intervention_done"
CLOSED = "field_service.intervention_closed"
CANCELLED = "field_service.intervention_cancelled"
VISIT_FAILED = "field_service.visit_failed"
LATE = "field_service.intervention_late"

NOTIFYING = (SCHEDULED, DONE, VISIT_FAILED, LATE)


def emit(event: str, **payload) -> None:
    transaction.on_commit(lambda: bus.publish(event, payload))


def payload(i, actor, **extra) -> dict:
    return {"id": str(i.id), "number": i.number, "entity_id": i.entity_id, "status": i.status,
            "customer_id": str(i.customer_id), "technician_id": i.technician_id,
            "actor_id": getattr(actor, "pk", None), "link": f"/field/{i.id}", **extra}
