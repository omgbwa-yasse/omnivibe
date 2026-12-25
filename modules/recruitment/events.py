"""Events of module 34, published on the Omni bus once the transaction commits."""
from __future__ import annotations

import logging

from django.db import transaction

from omni.events import bus

logger = logging.getLogger("omni.recruitment")

REQUISITION_DECIDED = "recruitment.requisition_decided"
OPENING_PUBLISHED = "recruitment.opening_published"
APPLICATION_MOVED = "recruitment.application_moved"
HIRED = "recruitment.hired"
ALERT = "recruitment.alert"


def emit(event: str, **payload) -> None:
    def _send() -> None:
        logger.info("event %s %s", event, payload.get("entity_id", ""))
        bus.publish(event, payload)
    transaction.on_commit(_send)
