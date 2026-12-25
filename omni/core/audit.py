"""Audit journal helper (module 6)."""
from __future__ import annotations

from typing import Any

from django.db import models

from .models import AuditLog


def _entity_id(obj: models.Model) -> int | None:
    """Entity of `obj`, following the organisation chart for units, positions and assignments."""
    from .models import Assignment, Entity, Position
    if isinstance(obj, Entity):
        return obj.pk
    if isinstance(obj, Position):
        return obj.unit.entity_id
    if isinstance(obj, Assignment):
        return obj.position.unit.entity_id
    return getattr(obj, "entity_id", None)


def log(*, actor, action: str, obj: models.Model, data: dict[str, Any] | None = None,
        entity_id: int | None = None) -> AuditLog:
    """Record one action on `obj`, in the caller's transaction."""
    meta = obj._meta
    return AuditLog.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        entity_id=entity_id if entity_id is not None else _entity_id(obj),
        action=action,
        object_type=f"{meta.app_label.removeprefix('omni_')}.{meta.model_name}",
        object_id=str(obj.pk),
        data=data or {},
    )


def history(obj: models.Model) -> models.QuerySet[AuditLog]:
    meta = obj._meta
    return AuditLog.objects.filter(
        object_type=f"{meta.app_label.removeprefix('omni_')}.{meta.model_name}", object_id=str(obj.pk),
    ).select_related("actor")
