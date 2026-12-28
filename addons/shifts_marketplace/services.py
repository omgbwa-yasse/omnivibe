"""Shift marketplace.

RG01 — only a planned shift of a published roster, not yet started, is offered; one open offer per shift.
RG02 — the taker is another employee of the unit; the shift, given to him, must pass the planning rules
       (rest, weekly maximum, overlap): checked when he takes it and again when it is approved.
RG03 — the planner approves (right shifts.plan on the unit); the shift then changes hands with a traced reason.
RG04 — the offer is withdrawn by its author while nobody approved it; a refusal needs a note.
"""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.utils import timezone

from omni.sector import RuleError, emit, transition

from .models import Offer


def offer(*, actor, shift, note: str = "") -> Offer:
    from modules.shifts.models import Roster, Shift
    if shift.status != Shift.Status.PLANNED or shift.roster.status != Roster.Status.PUBLISHED \
            or shift.starts_at <= timezone.now():
        raise RuleError("RG01", "Only a planned, published shift that has not started can be offered.")
    if Offer.objects.filter(shift=shift, state__in=(Offer.State.OPEN, Offer.State.CLAIMED)).exists():
        raise RuleError("RG01", "This shift is already offered.")
    return Offer.objects.create(entity_id=shift.entity_id, shift=shift, offered_by=shift.employee, note=note[:300],
                                created_by=actor if getattr(actor, "pk", None) else None)


def _fits(shift, employee) -> None:
    from modules.shifts.services.roster import _in_scope
    from modules.shifts.services.rules import check
    _in_scope(shift.roster, employee)
    original = shift.employee
    shift.employee = employee
    try:
        blocking, _w = check(shift, exclude_ids=(shift.pk,))
    finally:
        shift.employee = original
    if blocking:
        raise RuleError("RG02", blocking[0].get("message") or "The shift breaks a planning rule for this employee.")


def claim(o: Offer, *, actor=None, employee_id=None, **_):
    from modules.hr.models import Employee
    taker = Employee.objects.filter(pk=employee_id).first() if employee_id else \
        Employee.objects.filter(user=actor, entity_id=o.entity_id).first()
    if taker is None:
        raise RuleError("RG02", "No employee record to take this shift.")
    if taker.pk == o.offered_by_id:
        raise RuleError("RG02", "You cannot take your own shift.")
    try:
        _fits(o.shift, taker)
    except ValidationError as e:
        raise RuleError("RG02", " ".join(e.messages)) from e
    transition(o, Offer.State.CLAIMED, allowed=(Offer.State.OPEN,), action="claim")
    o.claimant = taker
    o.save()
    emit("shifts_marketplace.claimed", o, shift_id=str(o.shift_id))
    return o


def approve(o: Offer, *, actor=None, note: str = "", **_):
    from modules.shifts.services.roster import update_shift
    if o.state != Offer.State.CLAIMED or o.claimant_id is None:
        raise RuleError("RG03", "Nobody has taken this shift yet.")
    _fits(o.shift, o.claimant)
    update_shift(actor=actor, shift=o.shift, employee=o.claimant,
                 reason=f"Bourse aux créneaux : repris de {o.offered_by.full_name}")
    transition(o, Offer.State.APPROVED, allowed=(Offer.State.CLAIMED,), action="approve")
    o.decision_note = note[:300]
    o.save()
    emit("shifts_marketplace.approved", o, shift_id=str(o.shift_id))
    return o


def refuse(o: Offer, *, actor=None, note: str = "", **_):
    if not note.strip():
        raise RuleError("RG04", "Give the reason of the refusal.", "note")
    transition(o, Offer.State.REFUSED, allowed=(Offer.State.CLAIMED, Offer.State.OPEN), action="refuse")
    o.decision_note = note[:300]
    o.save()
    return o


def withdraw(o: Offer, *, actor=None, **_):
    if o.offered_by.user_id and getattr(actor, "pk", None) != o.offered_by.user_id:
        raise RuleError("RG04", "Only the author withdraws his offer.")
    transition(o, Offer.State.WITHDRAWN, allowed=(Offer.State.OPEN, Offer.State.CLAIMED), action="withdraw")
    o.save()
    return o
