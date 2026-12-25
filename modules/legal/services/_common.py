from __future__ import annotations

from django.core.exceptions import ValidationError

from omni.core import audit


def save(obj, actor, fields: list[str]) -> None:
    obj.updated_by = actor if getattr(actor, "is_authenticated", False) else None
    obj.save(update_fields=[*fields, "updated_by", "updated_at"])


def log(obj, actor, action: str, **data) -> None:
    audit.log(actor=actor, action=action, obj=obj, data={"number": getattr(obj, "number", ""), **data})


def required(value, field: str, message: str) -> str:
    value = (value or "").strip()
    if not value:
        raise ValidationError({field: [message]})
    return value
