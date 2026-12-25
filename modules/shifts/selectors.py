"""Reads of module 78 with the rights scope."""
from __future__ import annotations

from omni.core.models import Unit

from .services.common import can_unit


def units_with(user, permission: str, entity_id: int) -> list[int]:
    """Units of the entity on which `user` holds `permission` (entity grant = every unit)."""
    return [u for u in Unit.objects.filter(entity_id=entity_id).values_list("pk", flat=True)
            if can_unit(user, permission, entity_id, u)]
