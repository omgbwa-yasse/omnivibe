"""Events of module 78, published on the Omni bus once the transaction commits."""
from __future__ import annotations

import logging

from django.db import transaction

from omni.events import bus

logger = logging.getLogger("omni.shifts")

PUBLISHED = "shifts.published"
CHANGED = "shifts.changed"
LOCKED = "shifts.locked"
SWAPPED = "shifts.swapped"
ALERT = "shifts.alert"


def emit(event: str, **payload) -> None:
    def _send() -> None:
        logger.info("event %s %s", event, payload.get("roster_id", payload.get("entity_id", "")))
        bus.publish(event, payload)
    transaction.on_commit(_send)
