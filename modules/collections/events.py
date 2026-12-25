"""Events of module 126, published once the transaction commits."""
from __future__ import annotations

from django.db import transaction

from omni.events import bus

CASE_OPENED = "collections.case_opened"
REMINDER_SENT = "collections.reminder_sent"
PROMISE_BROKEN = "collections.promise_broken"
ESCALATED = "collections.case_escalated"
CASE_CLOSED = "collections.case_closed"


def emit(event: str, **payload) -> None:
    transaction.on_commit(lambda: bus.publish(event, payload))
