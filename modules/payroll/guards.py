"""Deletion guards (T6, RG01, RG13): used references are archived, closed data is never deleted, on every path."""
from __future__ import annotations

from django.db import models
from django.db.models.signals import pre_delete
from django.utils.translation import gettext as _

from .models import (
    Agency,
    Base,
    Constant,
    PayItem,
    PayPeriod,
    PayProfile,
    Payslip,
    SalaryGrid,
    Scale,
)

GUARDED = (PayItem, Base, Constant, Scale, PayProfile, SalaryGrid, Agency)
OWNED = {"PayItemVersion", "ConstantValue", "ScaleVersion", "PayProfileItem", "GridCell"}


class DeletionRefused(Exception):
    pass


def is_used(instance: models.Model) -> bool:
    if getattr(instance, "is_system", False):
        return True
    if isinstance(instance, PayItem):
        from .models import PayslipLine
        return PayslipLine.objects.filter(item=instance).exists() or instance.variables.exists() or \
            instance.fixed_elements.exists() or instance.profile_lines.exists()
    for rel in instance._meta.related_objects:
        if rel.one_to_many and rel.related_model.__name__ not in OWNED and \
                rel.related_model._default_manager.filter(**{rel.field.name: instance}).exists():
            return True
    return False


def _guard(sender, instance, **kwargs) -> None:
    if is_used(instance):
        raise DeletionRefused(_("This value is used: archive it instead of deleting it."))


def _closed(sender, instance, **kwargs) -> None:
    period = instance if isinstance(instance, PayPeriod) else instance.period
    if period.status == PayPeriod.Status.CLOSED:
        raise DeletionRefused(_("A closed period is kept: correct it with a recall."))


def connect() -> None:
    for model in GUARDED:
        pre_delete.connect(_guard, sender=model, dispatch_uid=f"pay_guard_{model.__name__}")
    for model in (PayPeriod, Payslip):
        pre_delete.connect(_closed, sender=model, dispatch_uid=f"pay_closed_{model.__name__}")
