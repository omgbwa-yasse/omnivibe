"""Global search provider of module 9 (registry: omni/search.py). Name only: personal data is never searched."""
from __future__ import annotations

from django.utils.translation import gettext as _

from omni.search import Hit

from .selectors import visible_contacts


def provider(*, user, query: str, limit: int) -> list[Hit]:
    qs = visible_contacts(user).filter(name__icontains=query).select_related("company").order_by("name")[:limit]
    return [Hit("contacts", "contact", str(c.pk), c.name,
                " · ".join(x for x in (c.company.name if c.company else "", str(c.get_kind_display()),
                                       "" if c.state == "active" else str(_("archived"))) if x),
                f"/contacts/{c.pk}") for c in qs]
