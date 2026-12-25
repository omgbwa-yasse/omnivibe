"""Events of module 120, published on the Omni bus once the transaction commits."""
from __future__ import annotations

import logging

from django.db import transaction

from omni.events import bus

logger = logging.getLogger("omni.products")

CREATED = "product.created"
UPDATED = "product.updated"
PRICE_CHANGED = "product.price_changed"
ARCHIVED = "product.archived"
RESTORED = "product.restored"


def emit(event: str, **payload) -> None:
    def _send() -> None:
        logger.info("event %s %s", event, payload.get("product_id", ""))
        bus.publish(event, payload)
    transaction.on_commit(_send)


def payload(product, actor, **extra) -> dict:
    return {"product_id": str(product.id), "entity_id": product.entity_id, "code": product.code,
            "kind": product.kind, "sale_price": str(product.sale_price), "currency": product.currency,
            "actor_id": getattr(actor, "id", None), **extra}
