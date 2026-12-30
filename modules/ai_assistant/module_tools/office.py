"""AI tools of module 147 (registry: omni/ai_tools.py). Read only, limited to the documents the user may open."""
from __future__ import annotations

from django.db.models import Q

from modules.office import services
from modules.office.models import RANK, Document
from omni.ai_tools import Tool, register

LONGEST = 20_000


def _link(d: Document) -> dict:
    return {"id": d.pk, "name": d.name, "kind": d.kind, "owner": d.owner.get_username(),
            "modified": (d.edited_at or d.updated_at).isoformat(), "link": f"/office/{d.pk}"}


def office_find_documents(*, user, entity_id: int, query: str = "") -> dict:
    qs = services.visible_documents(user).filter(entity_id=entity_id, trashed_at__isnull=True)
    for word in query.split()[:6]:
        qs = qs.filter(Q(name__icontains=word) | Q(text__icontains=word) | Q(description__icontains=word))
    return {"documents": [_link(d) for d in qs.select_related("owner").order_by("-updated_at")[:20]]}


def office_read_document(*, user, entity_id: int, document_id: int) -> dict:
    d = Document.objects.select_related("owner").filter(pk=document_id, entity_id=entity_id,
                                                        trashed_at__isnull=True).first()
    if d is None or services.rank(d, user) < RANK["view"]:
        return {"error": "Document not found, or not shared with this user."}
    services.need(d, user, "view")
    return {**_link(d), "text": d.text[:LONGEST], "cut": len(d.text) > LONGEST}


def register_tools() -> None:
    register(Tool(name="office_find_documents", module="office", access="read",
                  description="Find the user's own office documents and those shared with them (notes, Word, Excel, "
                              "PowerPoint, files) by words of their name or text; without a query, the latest ones.",
                  parameters={"type": "object", "properties": {"query": {"type": "string"}}},
                  handler=office_find_documents))
    register(Tool(name="office_read_document", module="office", access="read",
                  description="Read the text of one office document the user may open.",
                  parameters={"type": "object", "properties": {"document_id": {"type": "integer"}},
                              "required": ["document_id"]},
                  handler=office_read_document))
