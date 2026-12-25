"""F01 — reference data (audit types, audit universe) and F02 — annual plans."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import ensure_enabled
from omni.core.models import Unit
from omni.core.permissions import ensure_perm, entity_members

from .. import permissions as perms
from ..models import AuditableArea, AuditPlan, AuditType, Risk
from ._common import log, required

MAX_QUESTIONS = 100


def _labels(labels) -> dict:
    if not isinstance(labels, dict) or not any(str(v).strip() for v in labels.values()):
        raise ValidationError({"labels": [_("Give a label.")]})
    return {k: str(v).strip() for k, v in labels.items() if str(v).strip()}


def _active(value) -> bool:
    return value not in (False, "false", "0", 0, "off")


def _questions(value) -> list[str]:
    if isinstance(value, str):
        value = value.splitlines()
    if not isinstance(value, list):
        raise ValidationError({"checklist": [_("Give one question per line.")]})
    out = [str(q).strip()[:500] for q in value if str(q).strip()]
    if len(out) > MAX_QUESTIONS:
        raise ValidationError({"checklist": [_("At most 100 questions.")]})
    return out


@transaction.atomic
def save_type(*, actor, entity_id: int, code: str, labels: dict, prefix: str, standard: str = "",
              checklist=(), is_active=True) -> AuditType:
    """Create or update an audit type by code. A new prefix applies to the next numbers only."""
    ensure_enabled("internal_audit", entity_id)
    ensure_perm(actor, perms.MANAGE, entity_id=entity_id)
    code = required(code, "code", _("Give a code."))
    prefix = required(prefix, "prefix", _("Give a prefix.")).upper()
    if not prefix.isalnum() or len(prefix) > 6:
        raise ValidationError({"prefix": [_("Up to 6 letters or digits.")]})
    t, created = AuditType.objects.get_or_create(entity_id=entity_id, code=code,
                                                 defaults={"labels": _labels(labels), "prefix": prefix})
    t.labels, t.prefix, t.standard = _labels(labels), prefix, (standard or "").strip()[:120]
    t.checklist, t.is_active = _questions(checklist), _active(is_active)
    t.save()
    log(t, actor, "internal_audit.type_saved", code=code, created=created)
    return t


@transaction.atomic
def save_area(*, actor, entity_id: int, code: str, labels: dict, risk: str = Risk.MEDIUM, unit_id=None,
              owner_id=None, cycle_months=None, description: str = "", last_audit_on: dt.date | None = None,
              is_active=True) -> AuditableArea:
    """A01 — an entry of the audit universe."""
    ensure_enabled("internal_audit", entity_id)
    ensure_perm(actor, perms.MANAGE, entity_id=entity_id)
    code = required(code, "code", _("Give a code."))
    if risk not in Risk.values:
        raise ValidationError({"risk": [_("Unknown risk level.")]})
    unit = Unit.objects.filter(pk=unit_id, entity_id=entity_id).first() if unit_id else None
    if unit_id and unit is None:
        raise ValidationError({"unit_id": [_("Unknown unit.")]})
    if owner_id and not entity_members(entity_id).filter(pk=owner_id).exists():
        raise ValidationError({"owner_id": [_("Choose a member of the entity.")]})
    months = None
    if cycle_months not in (None, ""):
        try:
            months = int(cycle_months)
        except (TypeError, ValueError):
            raise ValidationError({"cycle_months": [_("Enter a whole number.")]}) from None
        if not 1 <= months <= 120:
            raise ValidationError({"cycle_months": [_("Between 1 and 120 months.")]})
    if last_audit_on and last_audit_on > timezone.localdate():
        raise ValidationError({"last_audit_on": [_("The date cannot be in the future.")]})
    a, created = AuditableArea.objects.get_or_create(entity_id=entity_id, code=code,
                                                     defaults={"labels": _labels(labels)})
    a.labels, a.risk, a.unit, a.owner_id, a.cycle_months = _labels(labels), risk, unit, owner_id or None, months
    a.description, a.is_active = (description or "").strip(), _active(is_active)
    if last_audit_on:
        a.last_audit_on = last_audit_on
    a.save()
    log(a, actor, "internal_audit.area_saved", code=code, created=created)
    return a


@transaction.atomic
def create_plan(*, actor, entity_id: int, year: int, title: str = "", notes: str = "") -> AuditPlan:
    """A02 — F02, RG10: one plan per year."""
    ensure_enabled("internal_audit", entity_id)
    ensure_perm(actor, perms.MANAGE, entity_id=entity_id)
    try:
        year = int(year)
    except (TypeError, ValueError):
        raise ValidationError({"year": [_("Enter a year.")]}) from None
    if not 2000 <= year <= 2100:
        raise ValidationError({"year": [_("Enter a year.")]})
    if AuditPlan.objects.filter(entity_id=entity_id, year=year).exists():
        raise ValidationError({"year": [_("A plan already exists for this year.")]})
    try:
        with transaction.atomic():
            p = AuditPlan.objects.create(entity_id=entity_id, year=year, title=(title or "").strip()[:200],
                                         notes=(notes or "").strip(), created_by=actor, updated_by=actor)
    except IntegrityError:
        raise ValidationError({"year": [_("A plan already exists for this year.")]}) from None
    log(p, actor, "internal_audit.plan_created", year=year)
    return p


@transaction.atomic
def approve_plan(*, actor, plan: AuditPlan) -> AuditPlan:
    """A04 — F02."""
    p = AuditPlan.objects.select_for_update().get(pk=plan.pk)
    ensure_perm(actor, perms.MANAGE, entity_id=p.entity_id)
    if p.status == AuditPlan.Status.APPROVED:
        raise ValidationError({"status": [_("The plan is already approved.")]})
    if not p.audits.exists():
        raise ValidationError({"status": [_("Add at least one audit to the plan first.")]})
    p.status, p.approved_by, p.approved_at = AuditPlan.Status.APPROVED, actor, timezone.now()
    p.updated_by = actor
    p.save(update_fields=["status", "approved_by", "approved_at", "updated_by", "updated_at"])
    log(p, actor, "internal_audit.plan_approved", year=p.year)
    return p
