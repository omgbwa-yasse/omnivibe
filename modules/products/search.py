"""Global search provider of module 120 (code, name, barcode)."""
from __future__ import annotations

from django.db.models import Q

from omni.search import Hit

from .selectors import visible_products


def provider(*, user, query: str, limit: int) -> list[Hit]:
    qs = (visible_products(user).filter(archived_at__isnull=True)
          .filter(Q(name__icontains=query) | Q(code__icontains=query) | Q(barcode=query)).order_by("name")[:limit])
    return [Hit("products", p.kind, str(p.pk), f"{p.code} — {p.name}",
                f"{p.get_kind_display()} · {p.sale_price} {p.currency} / {p.unit.label()}", f"/products/{p.pk}")
            for p in qs]
