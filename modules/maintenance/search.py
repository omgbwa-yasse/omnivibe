"""Global search provider of module 35 (module 122)."""
from __future__ import annotations

from django.db.models import Q

from omni.search import Hit

from .selectors import visible_equipment, visible_work_orders


def provider(*, user, query: str, limit: int) -> list[Hit]:
    eq = visible_equipment(user).filter(Q(code__icontains=query) | Q(name__icontains=query)
                                        | Q(serial_number__icontains=query))[:limit]
    wo = visible_work_orders(user).filter(Q(number__icontains=query) | Q(title__icontains=query)).order_by(
        "-created_at")[:limit]
    return ([Hit("maintenance", "equipment", str(e.pk), f"{e.code} {e.name}", e.get_status_display(),
                 f"/maintenance/equipment/{e.pk}") for e in eq]
            + [Hit("maintenance", "work_order", str(w.pk), f"{w.number} {w.title}", w.get_status_display(),
                   f"/maintenance/work-orders/{w.pk}") for w in wo])[:limit]
