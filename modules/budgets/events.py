"""Events of module 29, published once the transaction commits."""
from __future__ import annotations

from django.db import transaction

from omni.events import bus

SUBMITTED = "budget.submitted"
VOTED = "budget.voted"
THRESHOLD = "budget.threshold_reached"
COMMITTED = "budget.committed"
TRANSFERRED = "budget.credit_transferred"


def emit(event: str, **payload) -> None:
    transaction.on_commit(lambda: bus.publish(event, payload))
