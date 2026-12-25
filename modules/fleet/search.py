"""Global search provider of module 36: vehicles by plate, deliveries by number or recipient, rounds by number."""
from __future__ import annotations

from django.db.models import Q

from omni.search import Hit

from .selectors import visible_deliveries, visible_rounds, visible_vehicles


def provider(*, user, query: str, limit: int) -> list[Hit]:
    hits = [Hit("fleet", "vehicle", str(v.pk), v.plate, f"{v.make} {v.model}".strip() or v.type.label(),
                f"/fleet/vehicles/{v.pk}")
            for v in visible_vehicles(user).filter(plate__icontains=query.upper())[:limit]]
    hits += [Hit("fleet", "delivery", str(d.pk), f"{d.number} {d.recipient_name}", d.get_status_display(),
                 f"/fleet/deliveries/{d.pk}")
             for d in visible_deliveries(user).filter(Q(number__icontains=query) | Q(recipient_name__icontains=query)
                                                      | Q(origin__icontains=query))[:limit]]
    hits += [Hit("fleet", "round", str(r.pk), r.number, r.get_status_display(), f"/fleet/rounds/{r.pk}")
             for r in visible_rounds(user).filter(number__icontains=query)[:limit]]
    return hits[:limit]
