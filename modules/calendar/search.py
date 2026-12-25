"""Global search provider of module 10. Private events of others are never matched (RG13)."""
from __future__ import annotations

from django.utils import timezone

from omni.core.permissions import accessible_entities
from omni.search import Hit

from .selectors import can_see_detail, visible_events
from .settings import tz


def provider(*, user, query: str, limit: int) -> list[Hit]:
    hits: list[Hit] = []
    for entity_id in accessible_entities(user).values_list("pk", flat=True):
        zone = tz(entity_id)
        qs = (visible_events(user, entity_id).filter(title__icontains=query).select_related("calendar")
              .order_by("-start")[: limit * 4])
        for ev in qs:
            if not can_see_detail(user, ev):
                continue
            start = timezone.localtime(ev.start, zone)
            hits.append(Hit("calendar", "event", str(ev.pk), ev.title,
                            f"{start:%d/%m/%Y %H:%M} · {ev.calendar.name}", f"/calendar/{ev.pk}"))
            if len(hits) == limit:
                return hits
    return hits
