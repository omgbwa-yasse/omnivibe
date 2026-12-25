"""Events of the module, published on the Omni bus once the transaction commits."""
from __future__ import annotations

import logging

from django.db import transaction

from omni.events import bus

logger = logging.getLogger("omni.correspondence")

REGISTERED = "mail.registered"
ASSIGNED = "mail.assigned"
STARTED = "mail.started"
ANSWERED = "mail.answered"
CLOSED = "mail.closed"
DISMISSED = "mail.dismissed"
UPDATED = "mail.updated"


def emit(event: str, **payload) -> None:
    """Publish after commit: subscribers never see a mail that was rolled back."""
    def _send() -> None:
        logger.info("event %s %s", event, payload.get("number", ""))
        bus.publish(event, payload)
    transaction.on_commit(_send)


def payload(mail, actor) -> dict:
    return {
        "mail_id": str(mail.id), "number": mail.number, "entity_id": mail.entity_id,
        "status": mail.status, "assigned_unit_id": mail.assigned_unit_id,
        "actor_id": getattr(actor, "id", None),
    }
