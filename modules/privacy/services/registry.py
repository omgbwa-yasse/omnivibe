"""F01–F04 — data categories, record of processing activities, impact assessments."""
from __future__ import annotations

import calendar
import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import ensure_enabled
from omni.core.errors import InvalidTransition
from omni.core.models import Entity, Unit
from omni.core.permissions import PermissionDenied, ensure_perm, entity_members

from .. import events
from .. import permissions as perms
from .. import settings as conf
from ..models import DataCategory, ImpactAssessment, LegalBasis, Level, Processing
from ..selectors import can_edit_dpia, is_dpo
from ._common import log, required, save

P = Processing.Status
D = ImpactAssessment.Status
TEXT_FIELDS = ("name", "purpose", "legitimate_interest", "subjects", "recipients", "processors",
               "transfer_countries", "transfer_safeguard", "retention", "security_measures")


def _active(value) -> bool:
    return value not in (False, "false", "0", 0, "off")


def add_months(day: dt.date, months: int) -> dt.date:
    m = day.month - 1 + months
    year, month = day.year + m // 12, m % 12 + 1
    return dt.date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


@transaction.atomic
def save_category(*, actor, entity_id: int, code: str, labels: dict, sensitive=False, is_active=True) -> DataCategory:
    ensure_enabled("privacy", entity_id)
    ensure_perm(actor, perms.MANAGE, entity_id=entity_id)
    code = required(code, "code", _("Give a code."))
    if not isinstance(labels, dict) or not any(str(v).strip() for v in labels.values()):
        raise ValidationError({"labels": [_("Give a label.")]})
    labels = {k: str(v).strip() for k, v in labels.items() if str(v).strip()}
    c, created = DataCategory.objects.get_or_create(entity_id=entity_id, code=code, defaults={"labels": labels})
    c.labels, c.sensitive, c.is_active = labels, _active(sensitive), _active(is_active)
    c.save()
    log(c, actor, "privacy.category_saved", code=code, created=created)
    return c


def _categories(entity_id: int, ids) -> list[DataCategory]:
    ids = [i for i in (ids or []) if str(i).strip()]
    cats = list(DataCategory.objects.filter(entity_id=entity_id, pk__in=ids, is_active=True))
    if len(cats) != len(set(map(str, ids))):
        raise ValidationError({"category_ids": [_("Choose active data categories.")]})
    return cats


def _clean(entity_id: int, fields: dict) -> dict:
    out = {}
    for k in TEXT_FIELDS:
        if k in fields:
            out[k] = (fields[k] or "").strip()
    if "legal_basis" in fields:
        if fields["legal_basis"] not in LegalBasis.values:
            raise ValidationError({"legal_basis": [_("Choose the legal basis.")]})
        out["legal_basis"] = fields["legal_basis"]
    if "unit_id" in fields:
        uid = fields["unit_id"] or None
        if uid and not Unit.objects.filter(pk=uid, entity_id=entity_id).exists():
            raise ValidationError({"unit_id": [_("Unknown unit.")]})
        out["unit_id"] = uid
    if "owner_id" in fields:
        oid = fields["owner_id"] or None
        if oid and not entity_members(entity_id).filter(pk=oid).exists():
            raise ValidationError({"owner_id": [_("Choose a member of the entity.")]})
        out["owner_id"] = oid
    if "dpia_required" in fields:
        out["dpia_required"] = _active(fields["dpia_required"])
    return out


@transaction.atomic
def create_processing(*, actor, entity_id: int, name: str, legal_basis: str, category_ids=(), **fields) -> Processing:
    """C01 — F02; RG01, RG02."""
    from omni.core.sequences import next_number
    ensure_enabled("privacy", entity_id)
    ensure_perm(actor, perms.MANAGE, entity_id=entity_id)
    data = _clean(entity_id, {"name": name, "legal_basis": legal_basis, **fields})
    data["name"] = required(data["name"], "name", _("Give a name."))
    cats = _categories(entity_id, category_ids)
    entity = Entity.objects.get(pk=entity_id)
    p = Processing.objects.create(
        entity=entity, number=next_number(name="privacy_processing",
                                          pattern=conf.get(entity_id, conf.PROCESSING_PATTERN),
                                          entity=entity, on=timezone.localdate(), reset="never"),
        created_by=actor, updated_by=actor, **data)
    p.data_categories.set(cats)
    log(p, actor, "privacy.processing_created")
    return p


def _lock(p: Processing) -> Processing:
    return Processing.objects.select_for_update().get(pk=p.pk)


def _dpo(actor, p: Processing) -> None:
    if not is_dpo(actor, p.entity_id, p.unit_id):
        raise PermissionDenied(perms.MANAGE)


@transaction.atomic
def update_processing(*, actor, processing: Processing, category_ids=None, **fields) -> Processing:
    p = _lock(processing)
    _dpo(actor, p)
    if p.status == P.RETIRED:
        raise InvalidTransition(p.status, p.status)
    data = _clean(p.entity_id, fields)
    if "name" in data:
        data["name"] = required(data["name"], "name", _("Give a name."))
    changed = [k for k, v in data.items() if getattr(p, k) != v]
    for k in changed:
        setattr(p, k, data[k])
    if p.status == P.ACTIVE:
        _check_active(p, cats=_categories(p.entity_id, category_ids) if category_ids is not None else None)
    if changed:
        save(p, actor, [k.removesuffix("_id") for k in changed])
    if category_ids is not None:
        p.data_categories.set(_categories(p.entity_id, category_ids))
        changed.append("data_categories")
    if changed:
        log(p, actor, "privacy.processing_updated", fields=changed)
    return p


def _check_active(p: Processing, cats=None) -> None:
    """RG02–RG05."""
    if not p.purpose.strip():
        raise ValidationError({"purpose": [_("Describe the purpose.")]})
    if not p.retention.strip():
        raise ValidationError({"retention": [_("Give the retention period.")]})
    if p.legal_basis == LegalBasis.LEGITIMATE_INTEREST and not p.legitimate_interest.strip():
        raise ValidationError({"legitimate_interest": [_("Describe the legitimate interest pursued.")]})
    if p.transfer_countries.strip() and not p.transfer_safeguard.strip():
        raise ValidationError({"transfer_safeguard": [_("A transfer abroad needs a safeguard.")]})
    sensitive = any(c.sensitive for c in cats) if cats is not None else p.has_sensitive()
    if (sensitive or p.dpia_required) and not p.assessments.filter(status=D.VALIDATED).exists():
        raise ValidationError({"dpia": [_("This processing needs a validated impact assessment.")]})


@transaction.atomic
def activate_processing(*, actor, processing: Processing) -> Processing:
    """C04 — F02; RG03, RG13."""
    p = _lock(processing)
    _dpo(actor, p)
    if p.status == P.ACTIVE:
        raise InvalidTransition(p.status, P.ACTIVE)
    _check_active(p)
    today = timezone.localdate()
    p.status, p.activated_on, p.retired_reason = P.ACTIVE, today, ""
    p.next_review_on = add_months(today, conf.review_months(p.entity_id))
    save(p, actor, ["status", "activated_on", "retired_reason", "next_review_on"])
    log(p, actor, "privacy.processing_activated")
    events.emit(events.PROCESSING_ACTIVATED, **events.payload(p, actor, f"/privacy/processings/{p.id}"))
    return p


@transaction.atomic
def review_processing(*, actor, processing: Processing) -> Processing:
    """F03 — the DPO confirms the entry is still accurate."""
    p = _lock(processing)
    _dpo(actor, p)
    if p.status != P.ACTIVE:
        raise InvalidTransition(p.status, p.status)
    _check_active(p)
    p.next_review_on = add_months(timezone.localdate(), conf.review_months(p.entity_id))
    save(p, actor, ["next_review_on"])
    log(p, actor, "privacy.processing_reviewed")
    return p


@transaction.atomic
def retire_processing(*, actor, processing: Processing, reason: str) -> Processing:
    p = _lock(processing)
    _dpo(actor, p)
    if p.status == P.RETIRED:
        raise InvalidTransition(p.status, P.RETIRED)
    p.status, p.retired_reason = P.RETIRED, required(reason, "reason", _("Give the reason."))[:300]
    save(p, actor, ["status", "retired_reason"])
    log(p, actor, "privacy.processing_retired")
    return p


@transaction.atomic
def save_dpia(*, actor, processing: Processing, necessity: str = "", risks: str = "", measures: str = "",
              residual_risk: str = "", prior_consultation=False) -> ImpactAssessment:
    """F04 — write the current draft; a validated assessment is revised as a new version."""
    p = Processing.objects.get(pk=processing.pk)
    if not can_edit_dpia(actor, p):
        raise PermissionDenied(perms.MANAGE)
    if residual_risk and residual_risk not in Level.values:
        raise ValidationError({"residual_risk": [_("Unknown risk level.")]})
    a = p.assessments.select_for_update().order_by("-version").first()
    if a is not None and a.status == D.SUBMITTED:
        raise ValidationError({"status": [_("The assessment is being reviewed.")]})
    if a is None or a.status == D.VALIDATED:
        a = ImpactAssessment(entity_id=p.entity_id, processing=p, version=(a.version + 1) if a else 1,
                             author=actor, created_by=actor)
    a.necessity, a.risks, a.measures = necessity.strip(), risks.strip(), measures.strip()
    a.residual_risk, a.prior_consultation, a.status = residual_risk, _active(prior_consultation), D.DRAFT
    a.author, a.updated_by = actor, actor
    a.save()
    log(p, actor, "privacy.dpia_saved", version=a.version)
    return a


@transaction.atomic
def submit_dpia(*, actor, processing: Processing) -> ImpactAssessment:
    p = Processing.objects.get(pk=processing.pk)
    if not can_edit_dpia(actor, p):
        raise PermissionDenied(perms.MANAGE)
    a = p.assessments.select_for_update().order_by("-version").first()
    if a is None or a.status != D.DRAFT:
        raise ValidationError({"status": [_("There is no draft assessment to submit.")]})
    for field in ("necessity", "risks", "measures", "residual_risk"):
        if not getattr(a, field):
            raise ValidationError({field: [_("Complete the assessment before submitting it.")]})
    a.status = D.SUBMITTED
    save(a, actor, ["status"])
    log(p, actor, "privacy.dpia_submitted", version=a.version)
    from omni.core.permissions import has_perm
    dpos = [u.pk for u in entity_members(p.entity_id) if has_perm(u, perms.MANAGE, entity_id=p.entity_id)
            and u.pk != actor.pk]
    events.emit(events.DPIA_SUBMITTED, **events.payload(p, actor, f"/privacy/processings/{p.id}", recipient_ids=dpos,
                                                        title=_("Impact assessment of %(n)s to review") % {
                                                            "n": p.number}))
    return a


@transaction.atomic
def review_dpia(*, actor, processing: Processing, accepted: bool, note: str = "") -> ImpactAssessment:
    """RG12 — validated by a DPO who is not the author; high residual risk ⇒ prior consultation."""
    p = Processing.objects.get(pk=processing.pk)
    _dpo(actor, p)
    a = p.assessments.select_for_update().order_by("-version").first()
    if a is None or a.status != D.SUBMITTED:
        raise ValidationError({"status": [_("There is no submitted assessment.")]})
    if a.author_id == actor.pk:
        raise ValidationError({"status": [_("The author cannot validate their own assessment.")]})
    note = (note or "").strip()
    if accepted:
        if a.residual_risk == Level.HIGH and not a.prior_consultation:
            raise ValidationError({"prior_consultation": [
                _("A high residual risk requires the prior consultation of the supervisory authority.")]})
        a.status = D.VALIDATED
    else:
        if not note:
            raise ValidationError({"note": [_("Give the reason.")]})
        a.status = D.DRAFT
    a.reviewed_by, a.reviewed_at, a.review_note = actor, timezone.now(), note
    save(a, actor, ["status", "reviewed_by", "reviewed_at", "review_note"])
    log(p, actor, "privacy.dpia_reviewed", version=a.version, accepted=bool(accepted))
    return a
