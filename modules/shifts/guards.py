"""Deletion guards (pattern T6): a used reference is archived, never deleted, on every path."""
from __future__ import annotations

from django.db import models
from django.db.models.signals import pre_delete
from django.utils.translation import gettext as _

from .models import RotationCycle, ShiftType, Team, WorkPost

GUARDED = (ShiftType, WorkPost, Team, RotationCycle)
OWNED = {"CycleDay", "TeamMember", "Requirement"}


class DeletionRefused(Exception):
    pass


def is_used(instance: models.Model) -> bool:
    for rel in instance._meta.related_objects:
        if rel.one_to_many and rel.related_model.__name__ not in OWNED and \
                rel.related_model._default_manager.filter(**{rel.field.name: instance}).exists():
            return True
    if isinstance(instance, ShiftType):
        return instance.cycle_days.exists() or instance.requirements.exists() or instance.shifts.exists()
    return False


def _guard(sender, instance, **kwargs) -> None:
    if is_used(instance):
        raise DeletionRefused(_("This value is used: archive it instead of deleting it."))


def connect() -> None:
    for model in GUARDED:
        pre_delete.connect(_guard, sender=model, dispatch_uid=f"shf_guard_{model.__name__}")
