"""Business logic of the mail register: one function per activity (docs/04-activites.md)
and per transition (docs/05-etats.md). Views never change a mail without going through here.
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit, sequences
from omni.core.errors import InvalidTransition
from omni.core.models import Unit
from omni.core.permissions import ensure_perm

from .. import events
from .. import permissions as perms
from ..models import Mail
from ..settings import deadline_days, number_pattern, sequence_name

S = Mail.Status
EDITABLE_FIELDS = ("subject", "correspondent_id", "their_reference", "summary", "priority", "confidential",
                   "channel", "has_digital_copy")
UNSET: Any = object()


# ── helpers ───────────────────────────────────────────────────────────────────────────────
def _locked(mail: Mail) -> Mail:
    """Re-read the row with a lock so two clerks cannot move the same mail at once."""
    return Mail.objects.select_for_update().get(pk=mail.pk)


def _require(mail: Mail, action: str, *, from_states: tuple[str, ...], direction: str | None = None) -> None:
    if mail.status not in from_states or (direction and mail.direction != direction):
        raise InvalidTransition(mail.status, action)


def _validate(mail: Mail) -> None:
    """Field validation + entity isolation: links stay inside the mail's entity."""
    errors: dict[str, list[str]] = {}
    try:
        mail.full_clean(exclude=["number"])
    except ValidationError as e:
        errors.update(e.message_dict)
    contact_model = Mail._meta.get_field("correspondent").related_model  # module 9's public object
    if mail.correspondent_id and "correspondent" not in errors and not contact_model._default_manager.filter(
            pk=mail.correspondent_id, entity_id=mail.entity_id).exists():
        errors["correspondent"] = [_("The contact does not belong to this entity.")]
    if mail.assigned_unit_id and "assigned_unit" not in errors and not Unit.objects.filter(
            pk=mail.assigned_unit_id, entity_id=mail.entity_id).exists():
        errors["assigned_unit"] = [_("The unit does not belong to this entity.")]
    if errors:
        raise ValidationError(errors)


def _require_active_correspondent(mail: Mail) -> None:
    """New mail and corrections only name active contacts (archived ones stay in history)."""
    contact_model = Mail._meta.get_field("correspondent").related_model
    if not contact_model._default_manager.filter(pk=mail.correspondent_id, archived_at__isnull=True).exists():
        raise ValidationError({"correspondent": [_("This contact is archived.")]})


def _unit(entity_id: int, unit_id: int | None) -> Unit:
    unit = Unit.objects.filter(pk=unit_id).first() if unit_id else None
    if unit is None or unit.entity_id != entity_id:
        raise ValidationError({"assigned_unit": [_("Choose a unit of this entity.")]})
    return unit


def _next_number(mail: Mail) -> str:
    """Number from the entity's pattern (P01 / P02), yearly reset, gapless (row lock)."""
    return sequences.next_number(name=sequence_name(mail.direction),
                                 pattern=number_pattern(mail.entity_id, mail.direction),
                                 entity=mail.entity, on=mail.date, reset="yearly")


def _save(mail: Mail, actor, fields: list[str]) -> None:
    mail.updated_by = actor
    mail.save(update_fields=[*fields, "updated_by", "updated_at"])


# ── A01, A02 ──────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def register_mail(*, actor, entity_id: int, direction: str, correspondent_id: Any, subject: str,
                  date: dt.date | None = None, their_reference: str = "", channel: str = Mail.Channel.POST,
                  priority: str = Mail.Priority.NORMAL, confidential: bool = False, summary: str = "",
                  assigned_unit_id: int | None = None, due_on: dt.date | None = None,
                  in_reply_to: Mail | None = None, has_digital_copy: bool = False) -> Mail:
    """A01 / A02 — Register an incoming or outgoing mail; the number is given on save.

    An invalid mail does not consume a number (validation happens before numbering).
    With `assigned_unit_id` (incoming only) the mail is also assigned (A03) in the same step.
    """
    ensure_perm(actor, perms.ADD, entity_id=entity_id)
    mail = Mail(entity_id=entity_id, direction=direction,
                correspondent_id=correspondent_id,  # type: ignore[misc]  # None → field error from full_clean
                subject=(subject or "").strip(), date=date or timezone.localdate(),
                their_reference=their_reference, channel=channel, priority=priority,
                confidential=confidential, summary=summary, due_on=due_on, in_reply_to=in_reply_to,
                has_digital_copy=has_digital_copy,
                created_by=actor, updated_by=actor)
    unit: Unit | None = None
    if assigned_unit_id:
        if direction != Mail.Direction.INCOMING:
            raise ValidationError({"assigned_unit": [_("Only incoming mail is assigned to a unit.")]})
        unit = _unit(entity_id, assigned_unit_id)
        ensure_perm(actor, perms.ASSIGN, entity_id=entity_id, unit_id=unit.id)
        mail.assigned_unit, mail.status = unit, S.ASSIGNED
    _validate(mail)
    _require_active_correspondent(mail)
    if mail.due_on is None and direction == Mail.Direction.INCOMING and (days := deadline_days(entity_id)):
        mail.due_on = mail.date + dt.timedelta(days=days)       # P03 default deadline
    mail.number = _next_number(mail)
    mail.save()
    audit.log(actor=actor, action=events.REGISTERED, obj=mail, data={"number": mail.number})
    events.emit(events.REGISTERED, **events.payload(mail, actor))
    if unit is not None:
        audit.log(actor=actor, action=events.ASSIGNED, obj=mail, data={"unit": unit.name})
        events.emit(events.ASSIGNED, **events.payload(mail, actor))
    return mail


# ── A03, A04 ──────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def assign_mail(*, mail: Mail, unit_id: int, actor, due_on: dt.date | None = UNSET) -> Mail:
    """A03 — Assign an incoming mail to a unit; A04 — reassign it to another unit."""
    mail = _locked(mail)
    _require(mail, "assign", from_states=(S.REGISTERED, S.ASSIGNED, S.IN_PROGRESS), direction="in")
    unit = _unit(mail.entity_id, unit_id)
    ensure_perm(actor, perms.ASSIGN, entity_id=mail.entity_id, unit_id=unit.id)
    if mail.status != S.REGISTERED and unit.id == mail.assigned_unit_id:
        raise ValidationError({"assigned_unit": [_("The mail is already assigned to this unit.")]})
    previous = mail.assigned_unit.name if mail.assigned_unit else None
    mail.assigned_unit, mail.status = unit, S.ASSIGNED
    fields = ["assigned_unit", "status"]
    if due_on is not UNSET:
        mail.due_on = due_on
        fields.append("due_on")
    _validate(mail)
    _save(mail, actor, fields)
    audit.log(actor=actor, action=events.ASSIGNED, obj=mail, data={"unit": unit.name, "previous": previous})
    events.emit(events.ASSIGNED, **events.payload(mail, actor))
    return mail


# ── A05 ───────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def set_due_date(*, mail: Mail, due_on: dt.date | None, actor) -> Mail:
    """A05 — Set or change the answer due date."""
    mail = _locked(mail)
    if mail.is_final or mail.status == S.ANSWERED:
        raise InvalidTransition(mail.status, "set_due_date")
    ensure_perm(actor, perms.ASSIGN, entity_id=mail.entity_id, unit_id=mail.assigned_unit_id)
    mail.due_on = due_on
    _validate(mail)
    _save(mail, actor, ["due_on"])
    audit.log(actor=actor, action=events.UPDATED, obj=mail, data={"due_on": str(due_on) if due_on else None})
    events.emit(events.UPDATED, **events.payload(mail, actor))
    return mail


# ── A06 ───────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def start_mail(*, mail: Mail, actor) -> Mail:
    """A06 — The assigned unit takes the mail in charge."""
    mail = _locked(mail)
    _require(mail, "start", from_states=(S.ASSIGNED,), direction="in")
    ensure_perm(actor, perms.PROCESS, entity_id=mail.entity_id, unit_id=mail.assigned_unit_id)
    mail.status = S.IN_PROGRESS
    _save(mail, actor, ["status"])
    audit.log(actor=actor, action=events.STARTED, obj=mail)
    events.emit(events.STARTED, **events.payload(mail, actor))
    return mail


# ── A07 ───────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def answer_mail(*, mail: Mail, actor, subject: str, date: dt.date | None = None, channel: str = Mail.Channel.POST,
                their_reference: str = "", summary: str = "", confidential: bool | None = None) -> Mail:
    """A07 — Register the outgoing answer (to the same correspondent) and mark the original answered."""
    mail = _locked(mail)
    _require(mail, "answer", from_states=(S.ASSIGNED, S.IN_PROGRESS), direction="in")
    if Mail.objects.filter(in_reply_to=mail).exists():
        raise InvalidTransition(mail.status, "answer")
    ensure_perm(actor, perms.PROCESS, entity_id=mail.entity_id, unit_id=mail.assigned_unit_id)
    reply = register_mail(
        actor=actor, entity_id=mail.entity_id, direction=Mail.Direction.OUTGOING,
        correspondent_id=mail.correspondent_id, subject=subject, date=date, channel=channel,
        their_reference=their_reference, summary=summary,
        confidential=mail.confidential if confidential is None else confidential, in_reply_to=mail)
    # The answer belongs to the unit that wrote it: unit-scoped postes can see and close it.
    reply.assigned_unit_id = mail.assigned_unit_id
    reply.save(update_fields=["assigned_unit"])
    mail.status = S.ANSWERED
    _save(mail, actor, ["status"])
    audit.log(actor=actor, action=events.ANSWERED, obj=mail, data={"reply": reply.number})
    events.emit(events.ANSWERED, **events.payload(mail, actor), reply_id=str(reply.id))
    return reply


# ── A08 ───────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def close_mail(*, mail: Mail, actor) -> Mail:
    """A08 — Close: incoming after processing or answer; outgoing once sent."""
    mail = _locked(mail)
    if mail.direction == Mail.Direction.INCOMING:
        _require(mail, "close", from_states=(S.IN_PROGRESS, S.ANSWERED))
    else:
        _require(mail, "close", from_states=(S.REGISTERED,))
    ensure_perm(actor, perms.CLOSE, entity_id=mail.entity_id, unit_id=mail.assigned_unit_id)
    mail.status, mail.closed_at = S.CLOSED, timezone.now()
    _save(mail, actor, ["status", "closed_at"])
    audit.log(actor=actor, action=events.CLOSED, obj=mail)
    events.emit(events.CLOSED, **events.payload(mail, actor))
    return mail


# ── A09 ───────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def dismiss_mail(*, mail: Mail, reason: str, actor) -> Mail:
    """A09 — File an incoming mail without action; the reason is mandatory."""
    mail = _locked(mail)
    _require(mail, "dismiss", from_states=(S.REGISTERED, S.ASSIGNED, S.IN_PROGRESS), direction="in")
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError({"dismissal_reason": [_("Give the reason for filing without action.")]})
    ensure_perm(actor, perms.DISMISS, entity_id=mail.entity_id, unit_id=mail.assigned_unit_id)
    mail.status, mail.dismissal_reason = S.DISMISSED, reason
    _save(mail, actor, ["status", "dismissal_reason"])
    audit.log(actor=actor, action=events.DISMISSED, obj=mail, data={"reason": reason})
    events.emit(events.DISMISSED, **events.payload(mail, actor))
    return mail


# ── A10 ───────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def update_mail(*, mail: Mail, actor, changes: dict[str, Any]) -> Mail:
    """A10 — Correct subject, correspondent, reference, summary, priority, confidentiality, channel.

    Number, date, direction and status are never editable here (chronological register).
    """
    mail = _locked(mail)
    if mail.is_final:
        raise InvalidTransition(mail.status, "update")
    ensure_perm(actor, perms.CHANGE, entity_id=mail.entity_id, unit_id=mail.assigned_unit_id)
    forbidden = sorted(set(changes) - set(EDITABLE_FIELDS))
    if forbidden:
        raise ValidationError({f: [_("This field cannot be changed.")] for f in forbidden})
    before = {f: getattr(mail, f) for f in changes}
    for f, v in changes.items():
        setattr(mail, f, v)
    _validate(mail)
    if "correspondent_id" in changes and str(before["correspondent_id"]) != str(mail.correspondent_id):
        _require_active_correspondent(mail)
    changed = [f for f in changes if str(before[f]) != str(getattr(mail, f))]
    if not changed:
        return mail
    _save(mail, actor, [f.removesuffix("_id") if f == "correspondent_id" else f for f in changed])
    audit.log(actor=actor, action=events.UPDATED, obj=mail, data={"fields": changed})
    events.emit(events.UPDATED, **events.payload(mail, actor))
    return mail


def receipt_pdf(*, mail: Mail, actor) -> bytes:
    """Acknowledgement of receipt of an incoming mail, through the document engine (module 121)."""
    from modules.documents.services import render_pdf

    from ..selectors import can_see_confidential
    from ..templates_def import RECEIPT
    if mail.direction != Mail.Direction.INCOMING:
        raise ValidationError({"direction": [_("Only an incoming mail has an acknowledgement of receipt.")]})
    subject = mail.subject if can_see_confidential(actor, mail) else _("Confidential mail")
    context = {"mail": {"number": mail.number, "date": mail.date, "subject": subject,
                        "their_reference": mail.their_reference or "—",
                        "registered_on": timezone.localtime(mail.created_at).date()},
               "correspondent": {"name": mail.correspondent.name}}
    pdf = render_pdf(entity_id=mail.entity_id, code=RECEIPT, context=context)
    audit.log(actor=actor, action="mail.receipt_printed", obj=mail)
    return pdf
