"""F11 — work permits: request, approval (precautions, qualifications of module 129), close, expiry."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr.models import Employee
from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

from .. import events
from .. import models as m
from .. import permissions as perms
from ..settings import as_bool, as_int
from .common import actor_or_none, holders, next_number, notify, require

S = m.WorkPermit.Status


def max_hours(p_type: m.PermitType, entity_id: int) -> int:
    return p_type.max_hours or as_int("permit.max_hours", entity_id)


@transaction.atomic
def request_permit(*, actor, entity_id: int, ptype: m.PermitType, site: m.Site, work: str,
                   valid_from: dt.datetime, valid_to: dt.datetime, workers: list[Employee],
                   zone: m.Zone | None = None, contractor: str = "") -> m.WorkPermit:
    """A17 — RG16 duration bounded by the type or P10; workers of the entity."""
    require(actor, perms.VIEW, entity_id)
    if ptype.entity_id != entity_id or not ptype.is_active or site.entity_id != entity_id:
        raise ValidationError({"ptype_id": _("Unknown value.")})
    if zone is not None and zone.site_id != site.pk:
        raise ValidationError({"zone_id": _("The zone is not on this site.")})
    if not (work or "").strip():
        raise ValidationError({"work": _("This field is required.")})
    if valid_to <= valid_from:
        raise ValidationError({"valid_to": _("The end is before the start.")})
    if valid_to - valid_from > dt.timedelta(hours=max_hours(ptype, entity_id)):
        raise ValidationError({"valid_to": _("A permit of this type lasts at most %(h)s hours.") % {
            "h": max_hours(ptype, entity_id)}})
    if valid_to <= timezone.now():
        raise ValidationError({"valid_to": _("The period is already over.")})
    if not workers and not contractor.strip():
        raise ValidationError({"workers": _("Name the workers or the contractor.")})
    if any(w.entity_id != entity_id for w in workers):
        raise ValidationError({"workers": _("Unknown value.")})
    p = m.WorkPermit(entity_id=entity_id, ptype=ptype, site=site, zone=zone, work=work.strip(),
                     contractor=contractor.strip(), valid_from=valid_from, valid_to=valid_to,
                     requested_by=actor_or_none(actor), created_by=actor_or_none(actor))
    p.number = next_number("permit", entity_id, timezone.localtime(valid_from).date())
    p.save()
    p.workers.set(workers)
    audit.log(actor=actor, action="ohs.permit_requested", obj=p)
    approvers = holders(entity_id, perms.APPROVE_PERMIT) | ({site.manager_id} if site.manager_id else set())
    notify("N08", entity_id=entity_id, title=_("Work permit %(n)s to approve") % {"n": p.number},
           recipients=approvers, link="/ohs/permits", actor=actor)
    return p


def missing_qualifications(p: m.WorkPermit) -> list[dict]:
    """RG18 — each worker holds every qualification of the type on each day of the permit (module 129)."""
    if not p.ptype.qualifications or not is_enabled("training", p.entity_id):
        return []
    if not as_bool("permit.check_qualifications", p.entity_id):
        return []
    from modules.training import interface as training
    days = {timezone.localtime(p.valid_from).date(), timezone.localtime(p.valid_to).date()}
    out = []
    for w in p.workers.all():
        for code in p.ptype.qualifications:
            if not all(training.has_qualification(w.pk, code, d) for d in days):
                out.append({"employee": w.full_name, "employee_id": str(w.pk), "qualification": code})
    return out


@transaction.atomic
def approve(*, actor, permit: m.WorkPermit, precautions: list[str]) -> m.WorkPermit:
    """A18 — RG17 not by the requester; RG19 every precaution checked; RG18 qualifications."""
    p = m.WorkPermit.objects.select_for_update().get(pk=permit.pk)
    require(actor, perms.APPROVE_PERMIT, p.entity_id)
    if p.status != S.REQUESTED:
        raise InvalidTransition(p.status, S.APPROVED)
    if p.requested_by_id and p.requested_by_id == getattr(actor, "pk", None):
        raise PermissionDenied(perms.APPROVE_PERMIT)                       # separation of duties
    if p.valid_to <= timezone.now():
        raise ValidationError({"valid_to": _("The period is already over.")})
    missing_checks = [c for c in p.ptype.checklist if c not in (precautions or [])]
    if missing_checks:
        raise ValidationError({"precautions": _("Check every precaution: %(l)s") % {"l": ", ".join(missing_checks)}})
    missing = missing_qualifications(p)
    if missing:
        raise ValidationError({"workers": _("Missing qualifications: %(l)s") % {"l": ", ".join(
            f"{x['employee']} ({x['qualification']})" for x in missing)}})
    p.status, p.precautions = S.APPROVED, list(p.ptype.checklist)
    p.approved_by, p.approved_at = actor_or_none(actor), timezone.now()
    p.save()
    audit.log(actor=actor, action=events.PERMIT_APPROVED, obj=p)
    events.emit(events.PERMIT_APPROVED, entity_id=p.entity_id, permit_id=str(p.pk), number=p.number)
    if p.requested_by_id:
        notify("N08", entity_id=p.entity_id, title=_("Work permit %(n)s approved") % {"n": p.number},
               recipients={p.requested_by_id}, link="/ohs/permits", actor=actor)
    return p


@transaction.atomic
def reject(*, actor, permit: m.WorkPermit, reason: str) -> m.WorkPermit:
    p = m.WorkPermit.objects.select_for_update().get(pk=permit.pk)
    require(actor, perms.APPROVE_PERMIT, p.entity_id)
    if p.status != S.REQUESTED:
        raise InvalidTransition(p.status, S.REJECTED)
    if not (reason or "").strip():
        raise ValidationError({"reason": _("This field is required.")})
    p.status, p.note = S.REJECTED, reason.strip()
    p.save(update_fields=["status", "note", "updated_at"])
    audit.log(actor=actor, action="ohs.permit_rejected", obj=p, data={"reason": p.note})
    return p


@transaction.atomic
def close(*, actor, permit: m.WorkPermit, note: str = "") -> m.WorkPermit:
    """A19 — end of work: site returned safe."""
    p = m.WorkPermit.objects.select_for_update().get(pk=permit.pk)
    if not (can_close := (p.requested_by_id == getattr(actor, "pk", None))):
        require(actor, perms.APPROVE_PERMIT, p.entity_id)
    if p.status != S.APPROVED:
        raise InvalidTransition(p.status, S.CLOSED)
    p.status, p.closed_by, p.closed_at = S.CLOSED, actor_or_none(actor), timezone.now()
    p.note = note or p.note
    p.save()
    audit.log(actor=actor, action=events.PERMIT_CLOSED, obj=p, data={"by_requester": can_close})
    events.emit(events.PERMIT_CLOSED, entity_id=p.entity_id, permit_id=str(p.pk), number=p.number)
    return p


@transaction.atomic
def cancel(*, actor, permit: m.WorkPermit) -> m.WorkPermit:
    p = m.WorkPermit.objects.select_for_update().get(pk=permit.pk)
    if p.requested_by_id != getattr(actor, "pk", None):
        require(actor, perms.APPROVE_PERMIT, p.entity_id)
    if p.status != S.REQUESTED:
        raise InvalidTransition(p.status, S.CANCELLED)
    p.status = S.CANCELLED
    p.save(update_fields=["status", "updated_at"])
    return p


def expire_due(entity_id: int | None = None) -> int:
    """Automatic: an approved permit past its end becomes expired (never left active)."""
    qs = m.WorkPermit.objects.filter(status=S.APPROVED, valid_to__lt=timezone.now())
    if entity_id is not None:
        qs = qs.filter(entity_id=entity_id)
    return qs.update(status=S.EXPIRED, updated_at=timezone.now())
