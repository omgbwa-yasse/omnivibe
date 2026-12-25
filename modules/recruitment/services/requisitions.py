"""F01 — requisitions: draft → submitted → (hr_ok →) approved | rejected | cancelled (RG01, RG02)."""
from __future__ import annotations

from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr.models import Employee
from omni.core import audit, sequences
from omni.core.errors import InvalidTransition
from omni.core.models import Entity
from omni.core.permissions import PermissionDenied

from .. import events
from .. import permissions as perms
from ..models import Requisition
from ..settings import as_decimal, setting
from .common import actor_or_none, can, ensure_enabled, holders, notify, require

S = Requisition.Status
FIELDS = ("job", "unit", "headcount", "reason", "replaced_employee", "contract_kind", "salary", "currency",
          "wanted_on", "out_of_plan", "justification")


def _check(r: Requisition) -> None:
    errors = {}
    for f in ("job", "unit", "reason"):
        obj = getattr(r, f, None) if getattr(r, f"{f}_id", None) else None
        if obj is None:
            errors[f] = [_("This field is required.")]
        elif obj.entity_id != r.entity_id:
            errors[f] = [_("Choose a value of this entity.")]
    if r.replaced_employee_id and Employee.objects.filter(pk=r.replaced_employee_id).exclude(
            entity_id=r.entity_id).exists():
        errors["replaced_employee"] = [_("Choose an employee of this entity.")]
    if not r.headcount or r.headcount < 1:
        errors["headcount"] = [_("At least one position.")]
    if r.salary is not None and r.salary < 0:
        errors["salary"] = [_("Invalid amount.")]
    if errors:
        raise ValidationError(errors)


def _may_request(actor, entity_id: int, unit_id) -> bool:
    return can(actor, perms.MANAGE, entity_id) or can(actor, perms.REQUEST, entity_id, unit_id)


@transaction.atomic
def save_requisition(*, actor, entity_id: int, data: dict[str, Any], requisition: Requisition | None = None
                     ) -> Requisition:
    """F01 — a manager writes for their unit; only a draft changes."""
    ensure_enabled("recruitment", entity_id)
    r = requisition or Requisition(entity_id=entity_id, requested_by=actor_or_none(actor),
                                   created_by=actor_or_none(actor))
    if requisition and r.status != S.DRAFT:
        raise InvalidTransition(r.status, "update")
    for k, v in data.items():
        if k.removesuffix("_id") not in FIELDS:
            raise ValidationError({k: [_("This field cannot be set here.")]})
        setattr(r, k, v)
    _check(r)
    if not _may_request(actor, entity_id, r.unit_id):
        raise PermissionDenied(perms.REQUEST)
    if not r.currency:
        r.currency = r.entity.currency if r.entity_id else ""
    if not r.number:
        r.number = sequences.next_number(name="recruitment_requisition",
                                         pattern=setting("numbering.requisition_pattern", entity_id),
                                         entity=Entity.objects.get(pk=entity_id), on=timezone.localdate())
    r.updated_by = actor_or_none(actor)
    r.save()
    audit.log(actor=actor, action="recruitment.requisition_saved", obj=r, data={"number": r.number})
    return r


def _needs_direction(r: Requisition) -> bool:
    """RG01 — out of plan, or indicative salary above P02 (0 = always)."""
    threshold = as_decimal("requisition.direction_threshold", r.entity_id)
    return r.out_of_plan or threshold == 0 or (r.salary or 0) > threshold


@transaction.atomic
def requisition_action(*, actor, requisition: Requisition, action: str, note: str = "") -> Requisition:
    r = Requisition.objects.select_for_update().get(pk=requisition.pk)
    eid, uid = r.entity_id, getattr(actor, "pk", None)
    if action == "submit":
        if r.status != S.DRAFT:
            raise InvalidTransition(r.status, action)
        if not _may_request(actor, eid, r.unit_id):
            raise PermissionDenied(perms.REQUEST)
        r.status = S.SUBMITTED
        notify("N01", entity_id=eid, title=_("Requisition %(n)s to validate") % {"n": r.number},
               recipients=holders(eid, perms.MANAGE), actor=actor, link="/recruitment/requisitions")
    elif action == "validate":
        if r.status != S.SUBMITTED:
            raise InvalidTransition(r.status, action)
        require(actor, perms.APPROVE_REQUISITION, eid)
        r.validated_by = actor_or_none(actor)
        r.status = S.HR_OK if _needs_direction(r) else S.APPROVED
        if r.status == S.HR_OK:
            notify("N01", entity_id=eid, title=_("Requisition %(n)s to approve") % {"n": r.number},
                   recipients=holders(eid, perms.APPROVE_REQUISITION) - {r.validated_by_id}, actor=actor,
                   link="/recruitment/requisitions")
    elif action == "approve":
        if r.status != S.HR_OK:
            raise InvalidTransition(r.status, action)
        require(actor, perms.APPROVE_REQUISITION, eid)
        if uid and uid == r.validated_by_id:
            raise PermissionDenied(_("Separation of duties: the validator cannot also approve (RG02)."))
        r.status, r.decided_by = S.APPROVED, actor_or_none(actor)
    elif action == "reject":
        if r.status not in (S.SUBMITTED, S.HR_OK):
            raise InvalidTransition(r.status, action)
        require(actor, perms.APPROVE_REQUISITION, eid)
        if not note.strip():
            raise ValidationError({"note": [_("Give a reason.")]})
        r.status, r.decided_by = S.REJECTED, actor_or_none(actor)
    elif action == "cancel":
        if r.status not in (S.DRAFT, S.SUBMITTED, S.APPROVED) or r.openings.exclude(status="draft").exclude(
                status="cancelled").exists():
            raise InvalidTransition(r.status, action)
        if not (r.requested_by_id == uid or can(actor, perms.MANAGE, eid)):
            raise PermissionDenied(perms.MANAGE)
        r.status = S.CANCELLED
    else:
        raise InvalidTransition(r.status, action)
    if note:
        r.decision_note = note
    r.updated_by = actor_or_none(actor)
    r.save()
    audit.log(actor=actor, action=f"recruitment.requisition_{action}", obj=r, data={"note": note or None})
    if r.status in (S.APPROVED, S.REJECTED):
        events.emit(events.REQUISITION_DECIDED, entity_id=eid, requisition_id=str(r.pk), status=r.status)
        notify("N01", entity_id=eid, title=_("Requisition %(n)s: %(s)s") % {"n": r.number,
                                                                             "s": r.get_status_display()},
               recipients={r.requested_by_id}, actor=actor, link="/recruitment/requisitions")
    return r
