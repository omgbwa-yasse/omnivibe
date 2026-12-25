"""Events of module 10, published on the Omni bus once the transaction commits."""
from __future__ import annotations

import logging

from django.db import transaction

from omni.events import bus

logger = logging.getLogger("omni.calendar")

CALENDAR_CREATED = "calendar.calendar_created"
EVENT_CREATED = "calendar.event_created"
EVENT_UPDATED = "calendar.event_updated"
EVENT_CANCELLED = "calendar.event_cancelled"
INVITATION_ANSWERED = "calendar.invitation_answered"
PARTICIPANT_REMOVED = "calendar.participant_removed"


def emit(event: str, **payload) -> None:
    def _send() -> None:
        logger.info("event %s %s", event, payload.get("event_id", payload.get("calendar_id", "")))
        bus.publish(event, payload)
    transaction.on_commit(_send)


def payload(ev, actor, **extra) -> dict:
    """Recipients are listed so module 5 (Notifications) can deliver N01–N05 without reading our tables."""
    return {"event_id": str(ev.id), "entity_id": ev.entity_id, "calendar_id": str(ev.calendar_id),
            "status": ev.status, "start": ev.start.isoformat(), "end": ev.end.isoformat(),
            "organizer_id": ev.organizer_id, "actor_id": getattr(actor, "id", None),
            "participant_ids": [p.user_id for p in ev.participants.all() if p.user_id],
            "declined_ids": [p.user_id for p in ev.participants.all() if p.user_id and p.response == "declined"],
            **extra}
