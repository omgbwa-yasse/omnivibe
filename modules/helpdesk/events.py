"""Events of the module, published after commit. `recipient_ids`, `title`, `link` feed Notifications."""
from __future__ import annotations

import logging

from django.db import transaction

from omni.events import bus

logger = logging.getLogger("omni.helpdesk")

TICKET_CREATED = "helpdesk.ticket_created"
TICKET_ASSIGNED = "helpdesk.ticket_assigned"
TICKET_STARTED = "helpdesk.ticket_started"
TICKET_WAITING = "helpdesk.ticket_waiting"
TICKET_RESOLVED = "helpdesk.ticket_resolved"
TICKET_CLOSED = "helpdesk.ticket_closed"
TICKET_REOPENED = "helpdesk.ticket_reopened"
TICKET_CANCELLED = "helpdesk.ticket_cancelled"
COMMENT_ADDED = "helpdesk.comment_added"
ASSET_CREATED = "helpdesk.asset_created"
ASSET_ASSIGNED = "helpdesk.asset_assigned"
ASSET_RETURNED = "helpdesk.asset_returned"
ASSET_STATUS_CHANGED = "helpdesk.asset_status_changed"
SEAT_CHANGED = "helpdesk.license_seat_changed"
LICENSE_EXPIRING = "helpdesk.license_expiring"

NOTIFYING = (TICKET_CREATED, TICKET_ASSIGNED, TICKET_RESOLVED, COMMENT_ADDED, LICENSE_EXPIRING)


def emit(event: str, **payload) -> None:
    def _send() -> None:
        logger.info("event %s %s", event, payload.get("id", ""))
        bus.publish(event, payload)
    transaction.on_commit(_send)


def ticket_payload(ticket, actor, **extra) -> dict:
    return {"id": str(ticket.id), "ticket_id": str(ticket.id), "number": ticket.number, "entity_id": ticket.entity_id,
            "status": ticket.status, "priority": ticket.priority, "requester_id": ticket.requester_id,
            "assignee_id": ticket.assignee_id, "team_id": ticket.team_id, "actor_id": getattr(actor, "id", None),
            "link": f"/helpdesk/tickets/{ticket.id}", **extra}
