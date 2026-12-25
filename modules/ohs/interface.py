"""Public interface of module 128 for other modules (plain data; callers check their own rights)."""
from __future__ import annotations

from .services.reports import kpis


def indicators(entity_id: int, year: int | None = None) -> dict:
    return kpis(entity_id, year)


def has_active_permit(employee_id, at=None) -> bool:
    from django.utils import timezone

    from .models import WorkPermit
    at = at or timezone.now()
    return WorkPermit.objects.filter(workers__pk=employee_id, status="approved", valid_from__lte=at,
                                     valid_to__gte=at).exists()
