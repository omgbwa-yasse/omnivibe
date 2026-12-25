"""Events of module 27, published once the transaction commits."""
from __future__ import annotations

from django.db import transaction

from omni.events import bus

RECORDED = "cash_movement.recorded"
CANCELLED = "cash_movement.cancelled"
TRANSFER_DONE = "transfer.done"
STATEMENT_IMPORTED = "bank_statement.imported"
RECONCILED = "reconciliation.done"
COUNT_CLOSED = "cash_count.closed"


def emit(event: str, **payload) -> None:
    transaction.on_commit(lambda: bus.publish(event, payload))
