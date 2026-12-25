"""Deletion guards (pattern T6, RG31).

A reference row that any record points to is archived, never deleted; an employee who ever had a
contract is never deleted. The refusal holds for every path: services, API, admin, scripts and
`QuerySet.delete()` (pre_delete signal); PROTECT foreign keys add the database-level guarantee.
"""
from __future__ import annotations

from django.db import models
from django.db.models.signals import pre_delete
from django.utils.translation import gettext as _

from .models import (
    CollectiveAgreement,
    ContractType,
    DocumentType,
    Employee,
    EmployeeType,
    ExitReason,
    Job,
    JobFamily,
    SuspensionReason,
)

GUARDED_REFERENCES = (JobFamily, Job, CollectiveAgreement, EmployeeType, ContractType, SuspensionReason, ExitReason,
                      DocumentType)


class DeletionRefused(Exception):
    pass


def is_used(instance: models.Model) -> bool:
    """True if any other row points to `instance` (reverse relations of any module)."""
    for rel in instance._meta.related_objects:
        if rel.one_to_many and rel.related_model._default_manager.filter(**{rel.field.name: instance}).exists():
            return True
    return False


def _guard_reference(sender, instance, **kwargs) -> None:
    if is_used(instance):
        raise DeletionRefused(_("This value is used: archive it instead of deleting it."))


def _guard_employee(sender, instance: Employee, **kwargs) -> None:
    if instance.contracts.exists() or instance.status != Employee.Status.DRAFT:
        raise DeletionRefused(_("An employee who had a contract is never deleted: record the exit."))


def connect() -> None:
    for model in GUARDED_REFERENCES:
        pre_delete.connect(_guard_reference, sender=model, dispatch_uid=f"hr_guard_{model.__name__}")
    pre_delete.connect(_guard_employee, sender=Employee, dispatch_uid="hr_guard_employee")
