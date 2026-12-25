"""Global search provider of module 117 (module 122). Parties are searched only where the user sees inside."""
from __future__ import annotations

from django.db.models import Q

from omni.search import Hit

from .selectors import visible_matters


def provider(*, user, query: str, limit: int) -> list[Hit]:
    qs = visible_matters(user).filter(Q(number__icontains=query) | Q(title__icontains=query)
                                      | Q(court_reference__icontains=query)).distinct()
    return [Hit("legal", "matter", str(m.pk), f"{m.number} {m.title}", m.get_status_display(), f"/legal/{m.pk}")
            for m in qs[:limit]]
