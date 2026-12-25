"""Events of the module, published on the Omni bus once the transaction commits."""
from __future__ import annotations

import logging

from django.db import transaction

from omni.events import bus

logger = logging.getLogger("omni.archives")

PLAN_CHANGED = "filing_plan.changed"
FILED = "document.filed"
VERSIONED = "document.versioned"
UPDATED = "document.updated"
CLOSED = "document.closed"
DESTROYED = "document.destroyed"
KEPT = "document.kept"


def emit(event: str, **payload) -> None:
    def _send() -> None:
        logger.info("event %s %s", event, payload.get("document_id", payload.get("node_id", "")))
        bus.publish(event, payload)
    transaction.on_commit(_send)


def payload(document, actor) -> dict:
    return {"document_id": str(document.id), "entity_id": document.entity_id, "status": document.status,
            "node_id": document.node_id, "source_type": document.source_type, "source_id": document.source_id,
            "actor_id": getattr(actor, "id", None)}
