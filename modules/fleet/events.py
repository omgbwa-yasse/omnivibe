"""Events of module 36, published after commit. Titles never carry the recipient's identity or address."""
from __future__ import annotations

from django.db import transaction

from omni.events import bus

DELIVERY_CREATED = "fleet.delivery_created"
DELIVERY_DELIVERED = "fleet.delivery_delivered"
DELIVERY_FAILED = "fleet.delivery_failed"
ROUND_PLANNED = "fleet.round_planned"
ROUND_STARTED = "fleet.round_started"
ROUND_COMPLETED = "fleet.round_completed"
DOCUMENT_EXPIRING = "fleet.document_expiring"
DOCUMENT_EXPIRED = "fleet.document_expired"
LICENCE_EXPIRING = "fleet.licence_expiring"
SERVICE_DUE = "fleet.service_due"
FUEL_ANOMALY = "fleet.fuel_anomaly"
INCIDENT_REPORTED = "fleet.incident_reported"


def emit(event: str, **payload) -> None:
    transaction.on_commit(lambda: bus.publish(event, payload))


def payload(obj, actor, link: str, **extra) -> dict:
    return {"id": str(obj.id), "number": getattr(obj, "number", ""), "entity_id": obj.entity_id,
            "status": getattr(obj, "status", ""), "actor_id": getattr(actor, "pk", None), "link": link, **extra}
