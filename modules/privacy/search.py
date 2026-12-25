"""Global search provider of module 125: processings, and requests/breaches by number only (RG14)."""
from __future__ import annotations

from django.db.models import Q

from omni.search import Hit

from .selectors import visible_breaches, visible_processings, visible_requests


def provider(*, user, query: str, limit: int) -> list[Hit]:
    hits = [Hit("privacy", "processing", str(p.pk), f"{p.number} {p.name}", p.get_status_display(),
                f"/privacy/processings/{p.pk}")
            for p in visible_processings(user).filter(Q(number__icontains=query) | Q(name__icontains=query))[:limit]]
    hits += [Hit("privacy", "request", str(r.pk), r.number, r.get_kind_display(), f"/privacy/requests/{r.pk}")
             for r in visible_requests(user).filter(number__icontains=query)[:limit]]
    hits += [Hit("privacy", "breach", str(b.pk), f"{b.number} {b.title}", b.get_status_display(),
                 f"/privacy/breaches/{b.pk}")
             for b in visible_breaches(user).filter(Q(number__icontains=query) | Q(title__icontains=query))[:limit]]
    return hits[:limit]
