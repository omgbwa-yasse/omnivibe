"""Global search provider of module 12."""
from __future__ import annotations

from omni.search import Hit

from .selectors import visible_tasks


def provider(*, user, query: str, limit: int) -> list[Hit]:
    qs = visible_tasks(user).filter(title__icontains=query).order_by("-created_at")[:limit]
    return [Hit("tasks", "task", str(t.pk), t.title,
                f"{t.get_status_display()} · {t.get_priority_display()}", f"/tasks/{t.pk}") for t in qs]
