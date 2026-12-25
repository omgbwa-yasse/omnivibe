"""Events of module 119, published once the transaction commits."""
from __future__ import annotations

from django.db import transaction

from omni.events import bus

DISTRIBUTED = "analytic.entry_distributed"
REALLOCATED = "analytic.line_reallocated"


def emit(event: str, **payload) -> None:
    transaction.on_commit(lambda: bus.publish(event, payload))
