"""Global search provider of module 14. A confidential title is searched only for users allowed to read it."""
from __future__ import annotations

from omni.search import Hit

from .selectors import can_see_confidential, visible_documents


def provider(*, user, query: str, limit: int) -> list[Hit]:
    candidates = (visible_documents(user).filter(title__icontains=query).select_related("node")
                  .order_by("-created_at")[: limit * 4])
    hits = [Hit("archives", "document", str(d.pk), d.title, f"{d.node.code} · {d.get_status_display()}",
                f"/archives/{d.pk}") for d in candidates if can_see_confidential(user, d)]
    return hits[:limit]
