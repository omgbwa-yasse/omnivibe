"""Events of module 118, published after commit. `recipient_ids`, `title`, `link` feed Notifications."""
from __future__ import annotations

from django.db import transaction

from omni.events import bus

PLANNED = "internal_audit.audit_planned"
STARTED = "internal_audit.audit_started"
DRAFTED = "internal_audit.report_drafted"
ISSUED = "internal_audit.report_issued"
CLOSED = "internal_audit.audit_closed"
CANCELLED = "internal_audit.audit_cancelled"
ACTION_IMPLEMENTED = "internal_audit.action_implemented"
ACTION_REMINDER = "internal_audit.action_reminder"
ACTION_OVERDUE = "internal_audit.action_overdue"
RESPONSE_OVERDUE = "internal_audit.response_overdue"

NOTIFYING = (PLANNED, DRAFTED, ISSUED, ACTION_IMPLEMENTED, ACTION_REMINDER, ACTION_OVERDUE, RESPONSE_OVERDUE)


def emit(event: str, **payload) -> None:
    transaction.on_commit(lambda: bus.publish(event, payload))


def payload(a, actor, **extra) -> dict:
    """Never carries findings or working papers: notifications are read outside the module."""
    return {"id": str(a.id), "number": a.number, "entity_id": a.entity_id, "status": a.status,
            "actor_id": getattr(actor, "pk", None), "link": f"/internal-audit/{a.id}", **extra}
