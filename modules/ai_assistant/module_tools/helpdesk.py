"""AI tools of module 134 (registry: omni/ai_tools.py). Read only, filtered by the user's rights."""
from __future__ import annotations

from django.utils import timezone

from omni.ai_tools import Tool, register

from modules.helpdesk import selectors
from modules.helpdesk.models import Ticket


def helpdesk_open_tickets(*, user, entity_id: int, late_only: bool = False) -> dict:
    qs = selectors.visible_tickets(user).filter(entity_id=entity_id, status__in=Ticket.OPEN)
    if late_only:
        qs = qs.filter(resolution_due__lt=timezone.now())
    qs = qs.select_related("assignee").order_by("resolution_due")[:20]
    return {"tickets": [{"number": x.number, "title": x.title, "status": x.status, "priority": x.priority,
                         "resolution_due": x.resolution_due.isoformat() if x.resolution_due else None,
                         "assignee": x.assignee.get_username() if x.assignee_id else None,
                         "link": f"/helpdesk/tickets/{x.pk}"} for x in qs]}


def helpdesk_find_asset(*, user, entity_id: int, query: str) -> dict:
    qs = selectors.visible_assets(user).filter(entity_id=entity_id)
    qs = (qs.filter(name__icontains=query) | qs.filter(tag__icontains=query)
          | qs.filter(serial_number__icontains=query)).select_related("holder")[:10]
    return {"assets": [{"tag": a.tag, "name": a.name, "status": a.status,
                        "holder": a.holder.get_username() if a.holder_id else None} for a in qs]}


def register_tools() -> None:
    register(Tool(name="helpdesk_open_tickets", module="helpdesk", access="read",
                  description="Open helpdesk tickets of the entity, optionally only those past their resolution "
                              "deadline.",
                  parameters={"type": "object", "properties": {"late_only": {"type": "boolean"}}},
                  handler=helpdesk_open_tickets))
    register(Tool(name="helpdesk_find_asset", module="helpdesk", access="read",
                  description="Find an IT asset by name, inventory tag or serial number, with its holder.",
                  parameters={"type": "object", "properties": {"query": {"type": "string"}},
                              "required": ["query"]},
                  handler=helpdesk_find_asset))
