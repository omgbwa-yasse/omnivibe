"""Global search provider of module 31 (module 122). Never searches sensitive fields."""
from __future__ import annotations

from django.db.models import Q

from omni.search import Hit

from .selectors import visible_employees


def provider(*, user, query: str, limit: int) -> list[Hit]:
    qs = visible_employees(user).filter(anonymized_at__isnull=True).filter(
        Q(last_name__icontains=query) | Q(first_names__icontains=query) | Q(number__icontains=query)
        | Q(usage_name__icontains=query) | Q(work_email__icontains=query)).order_by("last_name")[:limit]
    return [Hit("hr", "employee", str(e.pk), e.full_name,
                " · ".join(x for x in (e.number, e.job.name if e.job else "", e.unit.name if e.unit else "") if x),
                f"/hr/employees/{e.pk}") for e in qs]
