"""Generic search providers (module 122) for the apps that registered none: vertical (omni/vertical.py) and
sector (omni/sector.py) apps. They search the text fields their screens show, only in the records the user may
view, in the entities where the app is installed (filter_queryset drops the others)."""
from __future__ import annotations

import re

from django.db import models

from omni.core.permissions import filter_queryset

TEXT = {"CharField", "SlugField", "TextField", "EmailField"}
# Never searched: a match would reveal them (secrets, personal or health data).
SECRET = re.compile(r"password|secret|token|key|iban|account_number|national_id|ssn|diagnos|medical|health|"
                    r"allerg|treatment|symptom|salary|note", re.I)


def _match(model, names: list[str], query: str) -> models.Q | None:
    cond = models.Q()
    for name in names:
        cond |= models.Q(**{f"{name}__icontains": query})
    if query.isdigit():
        cond |= models.Q(pk=int(query))
    return cond if names or query.isdigit() else None


def _text_fields(model, allowed: set[str] | None = None) -> list[str]:
    out = []
    for f in model._meta.concrete_fields:
        if f.get_internal_type() in TEXT and not SECRET.search(f.name) and (allowed is None or f.name in allowed):
            out.append(f.name)
    return out


def vertical_provider(module: str):
    def provider(*, user, query: str, limit: int):
        from omni.search import Hit
        from omni.vertical import REGISTRY, row_label
        hits = []
        for r in REGISTRY.get(module, []):
            hidden = set(getattr(r, "sensitive", ()) or ())
            cond = _match(r.model, _text_fields(r.model, set(r.fields) - hidden), query)
            if cond is None:
                continue
            qs = filter_queryset(r.model.objects.all(), user, r.perm("view")).filter(cond)
            if hasattr(r.model, "archived_at"):
                qs = qs.filter(archived_at__isnull=True)
            slug = r.endpoint.split("/", 1)[1]
            for obj in qs.order_by("-pk")[:limit]:
                hits.append(Hit(module=module, type=r.label or slug, id=str(obj.pk), title=row_label(obj),
                                subtitle=r.label or slug, link=f"/apps/{module}/{slug}/{obj.pk}"))
        return hits[:limit]
    return provider


def sector_provider(prefix: str):
    def provider(*, user, query: str, limit: int):
        from django.apps import apps

        from omni.search import Hit
        from omni.sector import SECTOR, _slug
        from omni.sector_i18n import fr
        from omni.vertical import row_label
        hits = []
        for model in apps.get_app_config(SECTOR[prefix]["app_label"]).get_models():
            if not any(f.name == "entity" for f in model._meta.concrete_fields):
                continue
            cond = _match(model, _text_fields(model), query)
            if cond is None:
                continue
            kind = fr(str(model._meta.verbose_name)).capitalize()
            qs = filter_queryset(model.objects.all(), user, f"{prefix}.view").filter(cond)
            for obj in qs.order_by("-pk")[:limit]:
                hits.append(Hit(module=prefix, type=kind, id=str(obj.pk), title=row_label(obj), subtitle=kind,
                                link=f"/apps/{prefix}/{_slug(model)}/{obj.pk}"))
        return hits[:limit]
    return provider


def providers() -> dict:
    """{module: provider} for every vertical or sector app (the registry keeps the hand-written ones first)."""
    from omni.sector import SECTOR
    from omni.vertical import REGISTRY
    out = {m: vertical_provider(m) for m in REGISTRY}
    out.update({p: sector_provider(p) for p in SECTOR if p not in out})
    return out
