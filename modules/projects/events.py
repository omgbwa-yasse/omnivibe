"""Events of module 13, published on the Omni bus once the transaction commits."""
from __future__ import annotations

import logging

from django.db import transaction

from omni.events import bus

logger = logging.getLogger("omni.projects")

CREATED = "project.created"
BUDGET_UPDATED = "project.budget_updated"
ACTIVATED = "project.activated"
BUDGET_OVERRUN = "project.budget_overrun"
ON_HOLD = "project.on_hold"
RESUMED = "project.resumed"
CLOSED = "project.closed"
CANCELLED = "project.cancelled"
MILESTONE_REACHED = "project.milestone_reached"
MILESTONE_MISSED = "project.milestone_missed"


def emit(event: str, **payload) -> None:
    def _send() -> None:
        logger.info("event %s %s", event, payload.get("project_id", ""))
        bus.publish(event, payload)
    transaction.on_commit(_send)


def payload(project, actor, **extra) -> dict:
    return {"project_id": str(project.id), "entity_id": project.entity_id, "code": project.code,
            "status": project.status, "manager_id": project.manager_id,
            "actor_id": getattr(actor, "id", None), **extra}
