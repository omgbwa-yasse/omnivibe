"""Events of module 124 (published after commit)."""
from __future__ import annotations

from django.db import transaction

from omni.events import bus

INVOICE_ISSUED = "billing.invoice_issued"
INVOICE_PAID = "billing.invoice_paid"
OVERDUE = "billing.invoice_overdue"
SUSPENDED = "billing.subscription_suspended"
REACTIVATED = "billing.subscription_reactivated"


def emit(event: str, **payload) -> None:
    transaction.on_commit(lambda: bus.publish(event, payload))
