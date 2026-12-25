"""Global search provider of module 38 (module 122)."""
from __future__ import annotations

from django.db.models import Q

from omni.search import Hit

from .selectors import visible_actions, visible_ncs


def provider(*, user, query: str, limit: int) -> list[Hit]:
    ncs = visible_ncs(user).filter(Q(number__icontains=query) | Q(title__icontains=query))[:limit]
    acts = visible_actions(user).filter(Q(number__icontains=query) | Q(title__icontains=query))[:limit]
    return ([Hit("quality", "nonconformity", str(n.pk), f"{n.number} {n.title}", n.get_status_display(),
                 f"/quality/nc/{n.pk}") for n in ncs]
            + [Hit("quality", "action", str(a.pk), f"{a.number} {a.title}", a.get_status_display(),
                   f"/quality/actions?focus={a.pk}") for a in acts])[:limit]
