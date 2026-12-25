"""Events of module 33, published on the Omni bus once the transaction commits."""
from __future__ import annotations

import logging

from django.db import transaction

from omni.events import bus

logger = logging.getLogger("omni.attendance")

PUNCHED = "attendance.punched"
LEAVE_REQUESTED = "attendance.leave_requested"
LEAVE_APPROVED = "attendance.leave_approved"
LEAVE_REJECTED = "attendance.leave_rejected"
LEAVE_CANCELLED = "attendance.leave_cancelled"
BALANCE_CHANGED = "attendance.balance_changed"
HOLIDAY_CHANGED = "attendance.holiday_changed"
PERIOD_CLOSED = "attendance.period_closed"
PERIOD_REOPENED = "attendance.period_reopened"
FINAL_BALANCE = "attendance.final_balance"
ALERT = "attendance.alert"


def emit(event: str, **payload) -> None:
    def _send() -> None:
        logger.info("event %s %s", event, payload.get("employee_id", payload.get("entity_id", "")))
        bus.publish(event, payload)
    transaction.on_commit(_send)
