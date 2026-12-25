"""Deletion guards (pattern T6): a used reference is archived, never deleted, on every path."""
from __future__ import annotations

from django.db import models
from django.db.models.signals import pre_delete
from django.utils.translation import gettext as _

from .models import AbsenceType, OvertimeRule, WorkSchedule

GUARDED = (WorkSchedule, AbsenceType, OvertimeRule)


class DeletionRefused(Exception):
    pass


def is_used(instance: models.Model) -> bool:
    for rel in instance._meta.related_objects:
        if rel.one_to_many and rel.related_model.__name__ != "ScheduleSlot" and \
                rel.related_model._default_manager.filter(**{rel.field.name: instance}).exists():
            return True
    return False


def _guard(sender, instance, **kwargs) -> None:
    if is_used(instance):
        raise DeletionRefused(_("This value is used: archive it instead of deleting it."))


def connect() -> None:
    for model in GUARDED:
        pre_delete.connect(_guard, sender=model, dispatch_uid=f"att_guard_{model.__name__}")
