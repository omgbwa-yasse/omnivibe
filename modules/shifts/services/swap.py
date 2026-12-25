"""F11 — swaps and replacements: the colleague agrees, then a manager approves (SoD1: never one's own)."""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from modules.hr.models import Employee
from omni.core import audit
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

from .. import events
from .. import permissions as perms
from ..models import Roster, Shift, ShiftChange, SwapRequest
from ..settings import as_bool
from .common import actor_or_none, can_unit, is_self, managers_of, notify
from .rules import check

S = SwapRequest.Status


def _swappable(shift: Shift) -> None:
    """RG12 — a published (not locked), planned and future shift."""
    if shift.roster.status != Roster.Status.PUBLISHED or shift.status != Shift.Status.PLANNED or \
            shift.starts_at <= timezone.now():
        raise ValidationError({"shift": [_("Only a published shift to come can be swapped.")]})


@transaction.atomic
def request_swap(*, actor, shift: Shift, colleague: Employee, their_shift: Shift | None = None,
                 note: str = "") -> SwapRequest:
    if not as_bool("swaps.enabled", shift.entity_id):
        raise ValidationError({"__all__": [_("Swaps are disabled.")]})
    if not is_self(actor, shift.employee) and not can_unit(actor, perms.PLAN, shift.entity_id, shift.roster.unit_id):
        raise PermissionDenied(perms.PLAN)
    _swappable(shift)
    if colleague.pk == shift.employee_id or colleague.entity_id != shift.entity_id:
        raise ValidationError({"colleague": [_("Choose a colleague of the same entity.")]})
    if their_shift is not None:
        if their_shift.employee_id != colleague.pk:
            raise ValidationError({"their_shift": [_("This shift is not the colleague's.")]})
        _swappable(their_shift)
    if SwapRequest.objects.filter(shift=shift, status__in=[S.REQUESTED, S.ACCEPTED]).exists():
        raise ValidationError({"shift": [_("A swap is already pending for this shift.")]})
    req = SwapRequest.objects.create(entity_id=shift.entity_id, shift=shift, requester=shift.employee,
                                     colleague=colleague, their_shift=their_shift, note=note[:300],
                                     created_by=actor_or_none(actor))
    notify("N03", entity_id=shift.entity_id, recipients={colleague.user_id or 0}, actor=actor,
           title=_("%(e)s asks you to take the shift of %(d)s") % {"e": shift.employee.full_name, "d": shift.date})
    return req


@transaction.atomic
def answer(*, actor, req: SwapRequest, accept: bool) -> SwapRequest:
    if not is_self(actor, req.colleague):
        raise PermissionDenied("shifts.swap_answer")
    if req.status != S.REQUESTED:
        raise InvalidTransition(req.status, "answer")
    req.status, req.answered_at = (S.ACCEPTED if accept else S.REJECTED), timezone.now()
    req.save(update_fields=["status", "answered_at", "updated_at"])
    if accept:
        notify("N04", entity_id=req.entity_id, recipients=managers_of(req.requester, perms.APPROVE), actor=actor,
               title=_("Shift swap to approve: %(a)s → %(b)s") % {"a": req.requester.full_name,
                                                                  "b": req.colleague.full_name})
    else:
        notify("N05", entity_id=req.entity_id, recipients={req.requester.user_id or 0}, actor=actor,
               title=_("Your swap request was declined"))
    return req


def _move(actor, shift: Shift, to: Employee, reason: str) -> None:
    before = {"employee_id": str(shift.employee_id)}
    shift.employee = to
    ShiftChange.objects.create(entity_id=shift.entity_id, shift=shift, kind="swapped", before=before,
                               after={"employee_id": str(to.pk)}, reason=reason, created_by=actor_or_none(actor))


@transaction.atomic
def decide(*, actor, req: SwapRequest, approve: bool, note: str = "") -> SwapRequest:
    unit_id = req.shift.roster.unit_id
    if is_self(actor, req.requester) or is_self(actor, req.colleague):          # RG13 SoD1, before the rights
        raise ValidationError({"__all__": [_("SoD1: you cannot decide a swap that concerns you.")]})
    if not can_unit(actor, perms.APPROVE, req.entity_id, unit_id):
        raise PermissionDenied(perms.APPROVE)
    if req.status != S.ACCEPTED:
        raise InvalidTransition(req.status, "decide")
    if approve:
        _swappable(req.shift)
        shift, theirs = req.shift, req.their_shift
        _move(actor, shift, req.colleague, "swap")
        if theirs is not None:
            _move(actor, theirs, req.requester, "swap")
        exclude = tuple(x.pk for x in (shift, theirs) if x is not None)
        for s in (shift, theirs):
            if s is not None:
                blocking, _w = check(s, exclude_ids=exclude)
                if blocking:
                    raise ValidationError({"__all__": [f"{b['code']} — {b['message']}" for b in blocking]})
        shift.save(update_fields=["employee", "updated_at"])
        if theirs is not None:
            theirs.save(update_fields=["employee", "updated_at"])
        events.emit(events.SWAPPED, entity_id=req.entity_id, swap_id=str(req.pk), shift_id=str(shift.pk),
                    their_shift_id=str(theirs.pk) if theirs else "", requester_id=str(req.requester_id),
                    colleague_id=str(req.colleague_id))
    req.status = S.APPROVED if approve else S.REJECTED
    req.decided_at, req.decided_by, req.decision_note = timezone.now(), actor_or_none(actor), note[:300]
    req.save(update_fields=["status", "decided_at", "decided_by", "decision_note", "updated_at"])
    audit.log(actor=actor, action="shifts.swap_decided", obj=req, data={"approved": approve})
    notify("N05", entity_id=req.entity_id, recipients={req.requester.user_id or 0, req.colleague.user_id or 0},
           actor=actor, title=_("Shift swap approved") if approve else _("Shift swap refused"))
    return req


@transaction.atomic
def cancel(*, actor, req: SwapRequest) -> SwapRequest:
    if not is_self(actor, req.requester):
        raise PermissionDenied("shifts.swap_cancel")
    if req.status not in (S.REQUESTED, S.ACCEPTED):
        raise InvalidTransition(req.status, "cancel")
    req.status = S.CANCELLED
    req.save(update_fields=["status", "updated_at"])
    return req
