"""Events of the module, published on the Omni bus once the transaction commits."""
from __future__ import annotations

import logging

from django.db import transaction

from omni.events import bus

logger = logging.getLogger("omni.contacts")

CREATED = "contact.created"
UPDATED = "contact.updated"
ARCHIVED = "contact.archived"
RESTORED = "contact.restored"
MERGED = "contact.merged"


def emit(event: str, **payload) -> None:
    def _send() -> None:
        logger.info("event %s %s", event, payload.get("contact_id", ""))
        bus.publish(event, payload)
    transaction.on_commit(_send)


def payload(contact, actor) -> dict:
    return {"contact_id": str(contact.id), "entity_id": contact.entity_id, "kind": contact.kind,
            "state": contact.state, "actor_id": getattr(actor, "id", None)}
