"""AI tools of module 148 (registry: omni/ai_tools.py). Read only, with the rights of the user."""
from __future__ import annotations

from django.db.models import Q
from django.utils import timezone

from modules.public_tenders import services
from modules.public_tenders.models import Bid, Notice
from omni.ai_tools import Tool, register

NO = {"error": "Not found, or not allowed for this user."}


def public_tenders_list(*, user, entity_id: int, query: str = "") -> dict:
    if not services.can(user, "view_notice", entity_id):
        return NO
    qs = Notice.objects.filter(entity_id=entity_id, archived_at__isnull=True, deadline__gte=timezone.now())
    for word in query.split()[:6]:
        qs = qs.filter(Q(title__icontains=word) | Q(reference__icontains=word) | Q(buyer__name__icontains=word)
                       | Q(summary__icontains=word))
    return {"notices": [{
        "id": n.pk, "reference": n.reference, "subject": n.title, "buyer": n.buyer.name, "status": n.status,
        "deadline": n.deadline.isoformat(), "estimated_amount": str(n.amount),
        "link": f"/apps/public_tenders/notices/{n.pk}"}
        for n in qs.select_related("buyer").order_by("deadline")[:30]]}


def public_tenders_bid(*, user, entity_id: int, bid_id: int) -> dict:
    b = Bid.objects.select_related("notice__buyer").filter(pk=bid_id, entity_id=entity_id).first()
    if b is None or not services.can(user, "view_bid", entity_id):
        return NO
    out = {"number": b.number, "title": b.title, "status": b.status, "buyer": b.notice.buyer.name,
           "deadline": b.notice.deadline.isoformat(), "score": str(b.score or ""), "summary": b.notice.summary[:4000],
           "link": f"/apps/public_tenders/bids/{b.pk}"}
    if b.status in Bid.OPEN:
        out["missing_before_deposit"] = services.missing(b)
    if services.can(user, "view_piece", entity_id):
        out["documents"] = [{"title": p.title, "envelope": p.section, "status": p.status, "due": str(p.due_on or "")}
                            for p in b.pieces.filter(archived_at__isnull=True)]
    if services.can(user, "view_priceline", entity_id):
        out["price"] = {"total_including_tax": str(b.total_incl), "margin_percent": str(b.margin_rate)}
    return out


def register_tools() -> None:
    register(Tool(name="public_tenders_list", module="public_tenders", access="read",
                  description="Calls for tenders still open to bids, by words of their subject, reference or buyer; "
                              "without a query, the nearest deadlines.",
                  parameters={"type": "object", "properties": {"query": {"type": "string"}}},
                  handler=public_tenders_list))
    register(Tool(name="public_tenders_bid", module="public_tenders", access="read",
                  description="State of our response to a call for tenders: deadline, documents of the file, what is "
                              "still missing before the deposit, price and margin when the user may see them.",
                  parameters={"type": "object", "properties": {"bid_id": {"type": "integer"}}, "required": ["bid_id"]},
                  handler=public_tenders_bid))
