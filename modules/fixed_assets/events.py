"""Events of module 30, published once the transaction commits."""
from __future__ import annotations

from django.db import transaction

from omni.events import bus

IN_SERVICE = "asset.in_service"
DEPRECIATION_POSTED = "asset.depreciation_posted"
DISPOSED = "asset.disposed"
REVALUED = "asset.revalued"
INVENTORY_CLOSED = "asset_inventory.closed"


def emit(event: str, **payload) -> None:
    transaction.on_commit(lambda: bus.publish(event, payload))
