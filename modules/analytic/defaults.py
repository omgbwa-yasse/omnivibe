"""Delivered axes (T11): idempotent, never overwrite. Sections are the entity's own: none are invented."""
from __future__ import annotations

AXES = [("cost_centers", "Centres de coût", "Cost centres", True),
        ("projects", "Projets", "Projects", False),
        ("sites", "Sites", "Sites", False)]


def install(entity_id: int) -> dict[str, int]:
    from .models import Axis

    created = 0
    for order, (code, fr, en, mandatory) in enumerate(AXES):
        _obj, new = Axis.objects.get_or_create(entity_id=entity_id, code=code, defaults={
            "labels": {"fr": fr, "en": en}, "order": order, "mandatory": mandatory})
        created += new
    return {"axes": created}
