"""F01, F02, F21 — reference data: jobs, pay grades, types, reasons, required documents, metadata.

Every reference follows RG31: a used reference is archived, never deleted.
"""
from __future__ import annotations

import datetime as dt
import re
from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils.translation import gettext as _

from omni.core import audit

from .. import events
from .. import permissions as perms
from ..guards import is_used
from ..models import Job, MetadataDefinition, PayGrade
from ..settings import as_bool
from .common import actor_or_none, require

ISCO = re.compile(r"^[0-9]{4}$")


def validate_isco(code: str, entity_id: int) -> None:
    """RG01 — 4 digits (ISCO-08 unit group); mandatory if P20."""
    if not code:
        if as_bool("jobs.isco_required", entity_id):
            raise ValidationError({"isco_code": [_("The ISCO-08 code is required.")]})
        return
    if not ISCO.match(code) or code[0] == "0" and code[1] not in "123":
        raise ValidationError({"isco_code": [_("Enter a 4-digit ISCO-08 code.")]})


@transaction.atomic
def save_reference(*, actor, model: type[models.Model], entity_id: int, data: dict[str, Any],
                   instance: models.Model | None = None) -> models.Model:
    """Create or change one reference row (any model of `models.reference`)."""
    require(actor, perms.MANAGE_REFERENCE, entity_id=entity_id)
    obj = instance or model(entity_id=entity_id, created_by=actor_or_none(actor))
    if instance is not None and "code" in data and data["code"] != getattr(instance, "code", None) \
            and is_used(instance):
        raise ValidationError({"code": [_("The code of a used reference cannot change.")]})
    for k, v in data.items():
        setattr(obj, k, v)
    if isinstance(obj, Job):
        validate_isco(obj.isco_code, entity_id)
    obj.updated_by = actor_or_none(actor)
    obj.full_clean()
    obj.save()
    audit.log(actor=actor, action="hr.reference_saved", obj=obj, data={"model": model.__name__})
    return obj


@transaction.atomic
def archive_reference(*, actor, instance: models.Model, active: bool = False) -> models.Model:
    """RG31 — archive (or restore); deletion is offered only for unused rows (guards.delete_reference)."""
    require(actor, perms.MANAGE_REFERENCE, entity_id=instance.entity_id)  # type: ignore[attr-defined]
    if not active and isinstance(instance, Job) and job_in_force(instance):
        raise ValidationError({"__all__": [_("This job is used by a contract in force.")]})
    instance.is_active = active  # type: ignore[attr-defined]
    instance.save(update_fields=["is_active", "updated_at"])
    audit.log(actor=actor, action="hr.reference_archived" if not active else "hr.reference_restored", obj=instance)
    return instance


def job_in_force(job: Job) -> bool:
    """RG31 — a job held by a contract in force or a working employee cannot be archived."""
    from ..models import Contract
    return Contract.objects.filter(job=job, status__in=["signed", "active"]).exists() or \
        job.employees.exclude(status="left").exists()


# ── F02 — pay grades ──────────────────────────────────────────────────────────────────────────
@transaction.atomic
def add_pay_grade(*, actor, agreement, category: str, step: str, minimum_salary: Decimal, currency: str,
                  effective_from: dt.date, next_step: str = "", next_step_after_months: int | None = None) -> PayGrade:
    """F02 — a revaluation adds a dated row; earlier rows are never changed (RG02)."""
    require(actor, perms.MANAGE_REFERENCE, entity_id=agreement.entity_id)
    if PayGrade.objects.filter(agreement=agreement, category=category, step=step,
                               effective_from=effective_from).exists():
        raise ValidationError({"effective_from": [_("This step already has a value at this date.")]})
    grade = PayGrade(entity_id=agreement.entity_id, agreement=agreement, category=category.strip(),
                     step=step.strip(), minimum_salary=minimum_salary, currency=currency,
                     effective_from=effective_from, next_step=next_step,
                     next_step_after_months=next_step_after_months, created_by=actor_or_none(actor))
    grade.full_clean()
    grade.save()
    audit.log(actor=actor, action=events.PAY_GRADE_CHANGED, obj=grade,
              data={"grade": str(grade), "minimum": str(minimum_salary)})
    events.emit(events.PAY_GRADE_CHANGED, entity_id=grade.entity_id, agreement_id=str(agreement.id),
                category=grade.category, step=grade.step, effective_from=str(effective_from),
                actor_id=getattr(actor, "id", None))
    return grade


def grade_on(*, agreement_id, category: str, step: str, on: dt.date) -> PayGrade | None:
    return (PayGrade.objects.filter(agreement_id=agreement_id, category=category, step=step, effective_from__lte=on)
            .order_by("-effective_from").first())


# ── F21 — metadata of an employee type (pattern T2) ──────────────────────────────────────────
def validate_metadata(employee_type_id, values: dict[str, Any]) -> dict[str, Any]:
    """Dynamic validation from the profile of the type; returns cleaned values."""
    defs = MetadataDefinition.objects.filter(employee_type_id=employee_type_id, is_active=True)
    errors: dict[str, list[str]] = {}
    out: dict[str, Any] = {}
    known = set()
    for d in defs:
        known.add(d.code)
        raw = (values or {}).get(d.code)
        if raw in (None, ""):
            if d.required:
                errors[f"metadata.{d.code}"] = [_("This field is required.")]
            continue
        try:
            if d.data_type == d.DataType.INTEGER:
                out[d.code] = int(raw)
            elif d.data_type == d.DataType.DECIMAL:
                out[d.code] = str(Decimal(str(raw)))
            elif d.data_type == d.DataType.DATE:
                out[d.code] = dt.date.fromisoformat(str(raw)).isoformat()
            elif d.data_type == d.DataType.BOOLEAN:
                out[d.code] = raw in (True, "true", "1", 1, "oui")
            elif d.data_type == d.DataType.CHOICE:
                if raw not in d.choices:
                    raise ValueError
                out[d.code] = raw
            else:
                out[d.code] = str(raw)[:500]
        except (ValueError, ArithmeticError):
            errors[f"metadata.{d.code}"] = [_("Invalid value.")]
    unknown = set(values or {}) - known
    for u in unknown:
        errors[f"metadata.{u}"] = [_("Unknown field for this employee type.")]
    if errors:
        raise ValidationError(errors)
    return out


@transaction.atomic
def delete_reference(*, actor, instance: models.Model) -> None:
    """T6 — delete an unused reference row (used rows are archived instead)."""
    require(actor, perms.MANAGE_REFERENCE, entity_id=instance.entity_id)  # type: ignore[attr-defined]
    if getattr(instance, "is_system", False) or is_used(instance):
        raise ValidationError({"__all__": [_("This value is used: archive it instead.")]})
    audit.log(actor=actor, action="hr.reference_deleted", obj=instance, data={"model": type(instance).__name__})
    instance.delete()


@transaction.atomic
def save_checklist_item(*, actor, template, label: str, due_days: int = 0, code: str = ""):
    """F10 — one task line of a checklist template."""
    from ..models import ChecklistTemplateItem
    require(actor, perms.MANAGE_REFERENCE, entity_id=template.entity_id)
    if not label.strip():
        raise ValidationError({"label": [_("This field is required.")]})
    order = template.items.count()
    item = ChecklistTemplateItem.objects.create(template=template, label=label.strip(), due_days=due_days,
                                                code=code, order=order)
    audit.log(actor=actor, action="hr.reference_saved", obj=template, data={"item": item.label})
    return item


@transaction.atomic
def remove_checklist_item(*, actor, template, item_id: int) -> None:
    require(actor, perms.MANAGE_REFERENCE, entity_id=template.entity_id)
    deleted, _n = template.items.filter(pk=item_id).delete()
    if not deleted:
        raise ValidationError({"__all__": [_("Unknown item.")]})
    audit.log(actor=actor, action="hr.reference_saved", obj=template, data={"removed_item": item_id})
