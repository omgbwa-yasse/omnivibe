"""Events of module 129, published on the Omni bus once the transaction commits."""
from __future__ import annotations

import logging

from django.db import transaction

from omni.events import bus

logger = logging.getLogger("omni.training")

SESSION_CLOSED = "training.session_closed"
QUALIFICATION_GRANTED = "training.qualification_granted"
QUALIFICATION_EXPIRED = "training.qualification_expired"
QUALIFICATION_REVOKED = "training.qualification_revoked"
NEED_DECIDED = "training.need_decided"
ALERT = "training.alert"


def emit(event: str, **payload) -> None:
    def _send() -> None:
        logger.info("event %s %s", event, payload.get("entity_id", ""))
        bus.publish(event, payload)
    transaction.on_commit(_send)
