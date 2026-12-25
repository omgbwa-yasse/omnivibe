"""Global search provider of module 134 (module 122)."""
from __future__ import annotations

from django.db.models import Q

from omni.search import Hit

from .selectors import visible_assets, visible_tickets


def provider(*, user, query: str, limit: int) -> list[Hit]:
    tickets = visible_tickets(user).filter(Q(number__icontains=query) | Q(title__icontains=query))[:limit]
    assets = visible_assets(user).filter(Q(tag__icontains=query) | Q(name__icontains=query)
                                         | Q(serial_number__icontains=query) | Q(hostname__icontains=query))[:limit]
    return ([Hit("helpdesk", "ticket", str(t.pk), f"{t.number} {t.title}", t.get_status_display(),
                 f"/helpdesk/tickets/{t.pk}") for t in tickets]
            + [Hit("helpdesk", "asset", str(a.pk), f"{a.tag} {a.name}", a.get_status_display(),
                   f"/helpdesk/assets/{a.pk}") for a in assets])[:limit]
