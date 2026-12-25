"""Events of module 125, published after commit. Titles never carry the requester's identity or breach details."""
from __future__ import annotations

from django.db import transaction

from omni.events import bus

REQUEST_RECEIVED = "privacy.request_received"
REQUEST_ASSIGNED = "privacy.request_assigned"
REQUEST_ANSWERED = "privacy.request_answered"
REQUEST_DUE_SOON = "privacy.request_due_soon"
REQUEST_OVERDUE = "privacy.request_overdue"
BREACH_DECLARED = "privacy.breach_declared"
BREACH_DEADLINE = "privacy.breach_deadline"
BREACH_CLOSED = "privacy.breach_closed"
PROCESSING_ACTIVATED = "privacy.processing_activated"
DPIA_SUBMITTED = "privacy.dpia_submitted"
REVIEW_DUE = "privacy.review_due"


def emit(event: str, **payload) -> None:
    transaction.on_commit(lambda: bus.publish(event, payload))


def payload(obj, actor, link: str, **extra) -> dict:
    return {"id": str(obj.id), "number": getattr(obj, "number", ""), "entity_id": obj.entity_id,
            "status": getattr(obj, "status", ""), "actor_id": getattr(actor, "pk", None), "link": link, **extra}
