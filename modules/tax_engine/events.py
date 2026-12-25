"""Events of module 26, published once the transaction commits."""
from __future__ import annotations

from django.db import transaction

from omni.events import bus

TAX_CREATED = "tax.created"
TAX_UPDATED = "tax.updated"
RATE_ADDED = "tax.rate_added"
TAX_ARCHIVED = "tax.archived"
DEFAULTS_INSTALLED = "tax.defaults_installed"


def emit(event: str, **payload) -> None:
    transaction.on_commit(lambda: bus.publish(event, payload))
