"""Events of module 32, published on the Omni bus once the transaction commits."""
from __future__ import annotations

import logging

from django.db import transaction

from omni.events import bus

logger = logging.getLogger("omni.payroll")

CALCULATED = "payroll.calculated"
VALIDATED = "payroll.validated"
CLOSED = "payroll.closed"
ALERT = "payroll.alert"


def emit(event: str, **payload) -> None:
    def _send() -> None:
        logger.info("event %s %s", event, payload.get("period_id", payload.get("entity_id", "")))
        bus.publish(event, payload)
    transaction.on_commit(_send)
