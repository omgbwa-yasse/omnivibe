"""Events of module 128, published on the Omni bus once the transaction commits."""
from __future__ import annotations

import logging

from django.db import transaction

from omni.events import bus

logger = logging.getLogger("omni.ohs")

INCIDENT_REPORTED = "ohs.incident_reported"
INCIDENT_CLOSED = "ohs.incident_closed"
ACCIDENT_DECLARED = "ohs.accident_declared"
PERMIT_APPROVED = "ohs.permit_approved"
PERMIT_CLOSED = "ohs.permit_closed"
ALERT = "ohs.alert"


def emit(event: str, **payload) -> None:
    def _send() -> None:
        logger.info("event %s %s", event, payload.get("entity_id", ""))
        bus.publish(event, payload)
    transaction.on_commit(_send)
