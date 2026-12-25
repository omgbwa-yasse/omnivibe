"""Events of module 117, published after commit. `recipient_ids`, `title`, `link` feed Notifications."""
from __future__ import annotations

from django.db import transaction

from omni.events import bus

ADVICE_REQUESTED = "legal.advice_requested"
OPENED = "legal.matter_opened"
ASSIGNED = "legal.matter_assigned"
PROVISION_CHANGED = "legal.provision_changed"
CLOSED = "legal.matter_closed"
REOPENED = "legal.matter_reopened"
HEARING_REMINDER = "legal.hearing_reminder"
DEADLINE_REMINDER = "legal.deadline_reminder"
DEADLINE_OVERDUE = "legal.deadline_overdue"
REVIEW_DUE = "legal.review_due"

NOTIFYING = (ADVICE_REQUESTED, ASSIGNED, CLOSED, HEARING_REMINDER, DEADLINE_REMINDER, DEADLINE_OVERDUE, REVIEW_DUE)


def emit(event: str, **payload) -> None:
    transaction.on_commit(lambda: bus.publish(event, payload))


def payload(m, actor, **extra) -> dict:
    """Never carries amounts or notes in the title: notifications are read outside the module."""
    return {"id": str(m.id), "number": m.number, "entity_id": m.entity_id, "status": m.status, "kind": m.kind,
            "actor_id": getattr(actor, "pk", None), "link": f"/legal/{m.id}", **extra}
