"""Global search provider of module 118 (module 122)."""
from __future__ import annotations

from django.db.models import Q

from omni.search import Hit

from .selectors import visible_audits


def provider(*, user, query: str, limit: int) -> list[Hit]:
    qs = visible_audits(user).filter(Q(number__icontains=query) | Q(title__icontains=query)).distinct()
    return [Hit("internal_audit", "audit", str(a.pk), f"{a.number} {a.title}", a.get_status_display(),
                f"/internal-audit/{a.pk}") for a in qs[:limit]]
