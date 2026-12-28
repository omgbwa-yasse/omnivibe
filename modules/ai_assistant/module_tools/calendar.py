"""AI tools of module 10."""
from __future__ import annotations

import datetime as dt

from django.utils import timezone

from omni.ai_tools import Tool, register

from modules.calendar.selectors import can_see_detail, visible_events
from modules.calendar.settings import tz


def my_events(*, user, entity_id: int, days: int = 7) -> dict:
    now = timezone.now()
    qs = (visible_events(user, entity_id).filter(start__gte=now, start__lte=now + dt.timedelta(days=min(int(days), 60)))
          .exclude(status="cancelled").order_by("start")[:30])
    zone = tz(entity_id)
    return {"events": [{"id": str(e.pk), "title": e.title if can_see_detail(user, e) else "Busy",
                        "start": timezone.localtime(e.start, zone).isoformat(),
                        "end": timezone.localtime(e.end, zone).isoformat()} for e in qs]}


def register_tools() -> None:
    register(Tool(name="my_events", module="calendar", access="read",
                  description="List the user's upcoming events (private events of others appear as Busy).",
                  parameters={"type": "object", "properties": {"days": {"type": "integer", "minimum": 1,
                                                                        "maximum": 60}}},
                  handler=my_events))
