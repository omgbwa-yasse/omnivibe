"""AI tools of module 5."""
from __future__ import annotations

from omni.ai_tools import Tool, register

from modules.notifications.models import Notification


def my_notifications(*, user, entity_id: int) -> dict:
    qs = Notification.objects.filter(recipient=user, read_at__isnull=True).order_by("-created_at")[:20]
    return {"unread": [{"title": n.title, "link": n.link, "at": n.created_at.isoformat()} for n in qs]}


def register_tools() -> None:
    register(Tool(name="my_notifications", module="notifications", access="read",
                  description="List the user's unread notifications.",
                  parameters={"type": "object", "properties": {}}, handler=my_notifications))
