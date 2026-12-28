"""Extra approval level for leave requests.

RG01 — when a request is submitted, one approval is opened per active rule it matches (days ≥ min_days, and the
       rule's absence type if set).
RG02 — while an approval is waiting or refused, the request cannot reach « approved » (the final HR / manager
       approval is refused with a readable message).
RG03 — only the approver named by the rule decides, and never on his own request; a refusal needs a note.
RG04 — a request cancelled or rejected closes its waiting approvals (nothing left to decide).
"""
from __future__ import annotations

from decimal import Decimal

from django.db.models.signals import pre_save
from django.utils import timezone

from omni.sector import RuleError, emit, transition

from .models import Approval, Rule

APPROVED = "approved"


def on_requested(event: str, payload: dict) -> None:
    from modules.attendance.models import LeaveRequest
    req = LeaveRequest.objects.filter(pk=payload.get("request_id")).select_related("absence_type").first()
    if req is None:
        return
    open_for(req)


def open_for(req) -> list[Approval]:
    out = []
    for rule in Rule.objects.filter(entity_id=req.entity_id, is_active=True, min_days__lte=Decimal(req.days or 0)):
        if rule.absence_type_id and rule.absence_type_id != req.absence_type_id:
            continue
        a, _ = Approval.objects.get_or_create(entity_id=req.entity_id, request=req, rule=rule,
                                              defaults={"approver": rule.approver})
        out.append(a)
    return out


def guard(sender, instance, **kwargs) -> None:
    """RG02 — pre_save on LeaveRequest."""
    if instance.status != APPROVED or not instance.pk:
        return
    old = type(instance).objects.filter(pk=instance.pk).values_list("status", flat=True).first()
    if old == APPROVED:
        return
    blocking = Approval.objects.filter(request_id=instance.pk).exclude(state=Approval.State.APPROVED)
    if blocking.exists():
        a = blocking.select_related("rule").first()
        word = "refused" if a.state == Approval.State.REFUSED else "is waiting for"
        raise RuleError("RG02", f"The extra approval « {a.rule.name} » {word} this request.")


def close_on_end(event: str, payload: dict) -> None:
    """RG04."""
    Approval.objects.filter(request_id=payload.get("request_id"), state=Approval.State.PENDING) \
        .update(state=Approval.State.REFUSED, note="Demande annulée ou refusée", decided_at=timezone.now())


def _decide(a: Approval, actor, to: str, note: str):
    if actor is None or actor.pk != a.approver_id:
        raise RuleError("RG03", "Only the approver named by the rule decides.")
    if a.request.employee.user_id == actor.pk:
        raise RuleError("RG03", "Nobody approves his own request.")
    if to == Approval.State.REFUSED and not note.strip():
        raise RuleError("RG03", "Give the reason of the refusal.", "note")
    transition(a, to, allowed=(Approval.State.PENDING,), action=to)
    a.note, a.decided_at = note.strip()[:300], timezone.now()
    a.save()
    emit(f"attendance_workflow.{to}", a, request_id=str(a.request_id))
    return a


def approve(a: Approval, *, actor=None, note: str = "", **_):
    return _decide(a, actor, Approval.State.APPROVED, note)


def refuse(a: Approval, *, actor=None, note: str = "", **_):
    return _decide(a, actor, Approval.State.REFUSED, note)


def connect() -> None:
    from modules.attendance.models import LeaveRequest
    pre_save.connect(guard, sender=LeaveRequest, dispatch_uid="attendance_workflow_guard")
