"""Events of the module, published on the Omni bus once the transaction commits."""
from __future__ import annotations

import logging

from django.db import transaction

from omni.events import bus

logger = logging.getLogger("omni.tasks")

CREATED = "task.created"
ASSIGNED = "task.assigned"
UPDATED = "task.updated"
STARTED = "task.started"
COMPLETED = "task.completed"
CANCELLED = "task.cancelled"
REOPENED = "task.reopened"


def emit(event: str, **payload) -> None:
    def _send() -> None:
        logger.info("event %s %s", event, payload.get("task_id", ""))
        bus.publish(event, payload)
    transaction.on_commit(_send)


def payload(task, actor) -> dict:
    return {"task_id": str(task.id), "entity_id": task.entity_id, "status": task.status,
            "assignee_id": task.assignee_id, "unit_id": task.unit_id, "source_type": task.source_type,
            "source_id": task.source_id, "actor_id": getattr(actor, "id", None)}
