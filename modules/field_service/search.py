"""Global search provider of module 77 (module 122)."""
from __future__ import annotations

from django.db.models import Q

from omni.search import Hit

from .selectors import visible_interventions


def provider(*, user, query: str, limit: int) -> list[Hit]:
    qs = visible_interventions(user).filter(Q(number__icontains=query) | Q(title__icontains=query)
                                            | Q(customer__name__icontains=query) | Q(site__name__icontains=query))
    return [Hit("field_service", "intervention", str(i.pk), f"{i.number} {i.title}",
                f"{i.customer.name} · {i.get_status_display()}", f"/field/{i.pk}") for i in qs[:limit]]
