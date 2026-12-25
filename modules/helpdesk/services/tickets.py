"""SD02 — tickets: one function per activity A01–A10 (docs/04) and transition (docs/05)."""
from __future__ import annotations

import datetime as dt
import logging

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.activation import ensure_enabled, is_enabled
from omni.core.errors import InvalidTransition
from omni.core.models import Entity, Unit
from omni.core.permissions import PermissionDenied, ensure_perm, entity_members, has_perm
from omni.core.sequences import next_number

from .. import events
from .. import permissions as perms
from .. import settings as conf
from ..models import Asset, Level, Priority, SlaRule, Ticket, TicketCategory, TicketComment
from ..selectors import is_agent, ticket_allowed_actions

logger = logging.getLogger("omni.helpdesk")
S = Ticket.Status


def priority_of(impact: str, urgency: str) -> str:
    """RG03 — impact × urgency matrix."""
    high = [impact, urgency].count(Level.HIGH)
    if high == 2:
        return Priority.CRITICAL
    if high == 1:
        return Priority.HIGH
    if impact == urgency == Level.MEDIUM:
        return Priority.MEDIUM
    return Priority.LOW


def sla_for(entity_id: int, category_id, priority: str) -> tuple[int | None, int]:
    """RG04 — rule of the category × priority, else general rule of the priority, else P05."""
    rule = (SlaRule.objects.filter(entity_id=entity_id, category_id=category_id, priority=priority).first()
            if category_id else None) or \
        SlaRule.objects.filter(entity_id=entity_id, category__isnull=True, priority=priority).first()
    if rule:
        return rule.response_hours, rule.resolution_hours
    return None, conf.default_resolution_hours(entity_id)


def _locked(t: Ticket) -> Ticket:
    return Ticket.objects.select_for_update().get(pk=t.pk)


def _require(t: Ticket, action: str, actor) -> None:
    if action in ticket_allowed_actions(actor, t):
        return
    states = {"assign": Ticket.OPEN, "start": (S.NEW, S.ASSIGNED), "wait": (S.IN_PROGRESS,), "resume": (S.WAITING,),
              "resolve": (S.IN_PROGRESS, S.WAITING), "close": (S.RESOLVED,), "reopen": (S.RESOLVED, S.CLOSED),
              "cancel": Ticket.OPEN, "comment": tuple(x for x in S.values if x != S.CANCELLED),
              "comment_internal": tuple(x for x in S.values if x != S.CANCELLED)}[action]
    if t.status not in states:
        raise InvalidTransition(t.status, action)
    if action == "reopen" and t.status == S.CLOSED:
        raise ValidationError({"__all__": [_("The reopening delay has passed: open a new ticket.")]})
    raise PermissionDenied(f"helpdesk.{action}")


def _save(t: Ticket, actor, fields: list[str]) -> None:
    t.updated_by = actor if getattr(actor, "is_authenticated", False) else None
    t.save(update_fields=[*fields, "updated_by", "updated_at"])


def _log(t: Ticket, actor, event: str, **data) -> None:
    audit.log(actor=actor, action=event, obj=t, data={"number": t.number, **data})


def _team_members(team_id: int | None, entity_id: int) -> list[int]:
    if not team_id:
        return []
    return [u.pk for u in entity_members(entity_id)
            if has_perm(u, perms.HANDLE, entity_id=entity_id, unit_id=team_id)]


# ── A01 ───────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def create_ticket(*, actor, entity_id: int, title: str, description: str = "", kind: str = Ticket.Kind.INCIDENT,
                  category_id=None, impact: str = Level.LOW, urgency: str = Level.LOW, asset_id=None) -> Ticket:
    """A01 — RG01 numbering, RG03 priority, RG04 due dates; team = default team of the category."""
    ensure_enabled("helpdesk", entity_id)
    ensure_perm(actor, perms.SUBMIT, entity_id=entity_id)
    errors: dict[str, list[str]] = {}
    category = None
    if category_id:
        category = TicketCategory.objects.filter(pk=category_id, entity_id=entity_id, is_active=True).first()
        if category is None:
            errors["category_id"] = [_("Choose an active category.")]
    asset = None
    if asset_id:
        asset = Asset.objects.filter(pk=asset_id, entity_id=entity_id).first()
        if asset is None or (asset.holder_id != actor.pk
                             and not has_perm(actor, perms.HANDLE, entity_id=entity_id)
                             and not has_perm(actor, perms.MANAGE_ASSETS, entity_id=entity_id)):
            errors["asset_id"] = [_("Choose one of your assets.")]
    if not (title or "").strip():
        errors["title"] = [_("Give a short title.")]
    if errors:
        raise ValidationError(errors)
    now = timezone.now()
    priority = priority_of(impact, urgency)
    resp, res = sla_for(entity_id, category_id, priority)
    entity = Entity.objects.get(pk=entity_id)
    t = Ticket(entity_id=entity_id, kind=kind, title=title.strip(), description=description, category=category,
               impact=impact, urgency=urgency, priority=priority, requester=actor, asset=asset,
               team=category.team if category else None, created_by=actor, updated_by=actor,
               response_due=now + dt.timedelta(hours=resp) if resp else None,
               resolution_due=now + dt.timedelta(hours=res))
    t.number = next_number(name="helpdesk.ticket", pattern=conf.pattern(entity, "ticket"), entity=entity,
                           on=timezone.localdate(), reset="yearly")
    try:
        t.full_clean(exclude=["entity", "created_by", "updated_by", "requester"])
    except ValidationError as e:
        raise ValidationError(e.message_dict) from None
    t.save()
    _log(t, actor, events.TICKET_CREATED)
    events.emit(events.TICKET_CREATED, **events.ticket_payload(
        t, actor, recipient_ids=[u for u in _team_members(t.team_id, entity_id) if u != actor.pk],
        title=_("New ticket %(n)s: %(t)s") % {"n": t.number, "t": t.title}))
    return t


# ── A02 ───────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def assign_ticket(*, actor, ticket: Ticket, assignee_id: int | None, team_id: int | None = None) -> Ticket:
    t = _locked(ticket)
    _require(t, "assign", actor)
    if team_id and not Unit.objects.filter(pk=team_id, entity_id=t.entity_id).exists():
        raise ValidationError({"team_id": [_("Choose a unit of this entity.")]})
    if assignee_id and not entity_members(t.entity_id).filter(pk=assignee_id).exists():
        raise ValidationError({"assignee_id": [_("This person holds no position in this entity.")]})
    if team_id:
        t.team_id = team_id
    t.assignee_id = assignee_id
    fields = ["assignee", "team"]
    if t.status == S.NEW and assignee_id:
        t.status = S.ASSIGNED
        fields.append("status")
    _save(t, actor, fields)
    _create_task(t, actor)
    _log(t, actor, events.TICKET_ASSIGNED, assignee_id=assignee_id)
    events.emit(events.TICKET_ASSIGNED, **events.ticket_payload(
        t, actor, recipient_ids=[assignee_id] if assignee_id and assignee_id != actor.pk else [],
        title=_("Ticket %(n)s is assigned to you") % {"n": t.number}))
    return t


def _create_task(t: Ticket, actor) -> None:
    """P07 — a task (module 12) for the agent."""
    if not t.assignee_id or t.task_id or not conf.create_task(t.entity_id) or not is_enabled("tasks", t.entity_id):
        return
    from modules.tasks.services.task import create_task
    task = create_task(actor=actor, entity_id=t.entity_id, title=f"{t.number} — {t.title}"[:200],
                       assignee_id=t.assignee_id, due_on=t.resolution_due.date() if t.resolution_due else None,
                       source=("helpdesk.ticket", str(t.id), t.number), system=True)
    t.task_id = task.id
    t.save(update_fields=["task_id"])


def _close_task(t: Ticket, actor) -> None:
    if not t.task_id or not is_enabled("tasks", t.entity_id):
        return
    from modules.tasks.models import Task
    from modules.tasks.services.task import complete_task
    task = Task.objects.filter(pk=t.task_id, status__in=Task.OPEN).first()
    if task is not None:
        complete_task(task=task, actor=actor, system=True)


# ── A03, A04 ──────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def start_ticket(*, actor, ticket: Ticket) -> Ticket:
    """A03 — take in charge (RG05: counts as first response); unassigned → mine."""
    t = _locked(ticket)
    _require(t, "start", actor)
    t.status = S.IN_PROGRESS
    fields = ["status"]
    if t.assignee_id is None:
        t.assignee = actor
        fields.append("assignee")
    if t.first_response_at is None:
        t.first_response_at = timezone.now()
        fields.append("first_response_at")
    _save(t, actor, fields)
    _log(t, actor, events.TICKET_STARTED)
    events.emit(events.TICKET_STARTED, **events.ticket_payload(t, actor))
    return t


@transaction.atomic
def wait_ticket(*, actor, ticket: Ticket, message: str) -> Ticket:
    """A04 — waiting for the user, with a public message; the resolution clock stops (RG08)."""
    t = _locked(ticket)
    _require(t, "wait", actor)
    if not (message or "").strip():
        raise ValidationError({"message": [_("Tell the user what you need.")]})
    t.status, t.waiting_since = S.WAITING, timezone.now()
    _save(t, actor, ["status", "waiting_since"])
    _add_comment(t, actor, message.strip(), internal=False)
    _log(t, actor, events.TICKET_WAITING)
    events.emit(events.TICKET_WAITING, **events.ticket_payload(t, actor))
    return t


def _resume(t: Ticket, actor) -> None:
    """RG08 — waited time pushes the resolution due date."""
    now = timezone.now()
    if t.waiting_since:
        waited = int((now - t.waiting_since).total_seconds() // 60)
        t.waited_minutes += waited
        if t.resolution_due:
            t.resolution_due += dt.timedelta(minutes=waited)
    t.status, t.waiting_since = S.IN_PROGRESS, None
    _save(t, actor, ["status", "waiting_since", "waited_minutes", "resolution_due"])
    events.emit(events.TICKET_STARTED, **events.ticket_payload(t, actor, resumed=True))


@transaction.atomic
def resume_ticket(*, actor, ticket: Ticket) -> Ticket:
    t = _locked(ticket)
    _require(t, "resume", actor)
    _resume(t, actor)
    _log(t, actor, events.TICKET_STARTED, resumed=True)
    return t


# ── A05 comments ──────────────────────────────────────────────────────────────────────────
def _add_comment(t: Ticket, actor, body: str, *, internal: bool) -> TicketComment:
    c = TicketComment.objects.create(entity_id=t.entity_id, ticket=t, author=actor, body=body, internal=internal,
                                     created_by=actor)
    agent = actor.pk != t.requester_id
    if not internal and agent and t.first_response_at is None:                              # RG05
        t.first_response_at = c.created_at
        t.save(update_fields=["first_response_at"])
    if not internal:
        recipients = [t.requester_id] if agent else ([t.assignee_id] if t.assignee_id else [])
        events.emit(events.COMMENT_ADDED, **events.ticket_payload(
            t, actor, recipient_ids=[r for r in recipients if r and r != actor.pk],
            title=_("New message on ticket %(n)s") % {"n": t.number}))
    return c


@transaction.atomic
def add_comment(*, actor, ticket: Ticket, body: str, internal: bool = False) -> TicketComment:
    """A05 — public or internal (RG06); the requester's answer resumes a waiting ticket (RG07)."""
    t = _locked(ticket)
    _require(t, "comment_internal" if internal else "comment", actor)
    if not (body or "").strip():
        raise ValidationError({"body": [_("Write a message.")]})
    c = _add_comment(t, actor, body.strip(), internal=internal)
    if t.status == S.WAITING and actor.pk == t.requester_id:
        _resume(t, actor)
    return c


# ── A06–A08, A10 ──────────────────────────────────────────────────────────────────────────
@transaction.atomic
def resolve_ticket(*, actor, ticket: Ticket, resolution: str) -> Ticket:
    t = _locked(ticket)
    _require(t, "resolve", actor)
    if not (resolution or "").strip():
        raise ValidationError({"resolution": [_("Describe the solution.")]})
    if t.status == S.WAITING:
        _resume(t, actor)
    now = timezone.now()
    t.status, t.resolution, t.resolved_at = S.RESOLVED, resolution.strip(), now
    fields = ["status", "resolution", "resolved_at"]
    if t.first_response_at is None:
        t.first_response_at = now
        fields.append("first_response_at")
    _save(t, actor, fields)
    _close_task(t, actor)
    _log(t, actor, events.TICKET_RESOLVED)
    events.emit(events.TICKET_RESOLVED, **events.ticket_payload(
        t, actor, recipient_ids=[t.requester_id] if t.requester_id != actor.pk else [],
        title=_("Your ticket %(n)s is resolved") % {"n": t.number}))
    return t


@transaction.atomic
def close_ticket(*, actor, ticket: Ticket, satisfaction: int | None = None, comment: str = "") -> Ticket:
    """A07 — confirmation by the requester (P08 satisfaction 1–5) or by an agent."""
    t = _locked(ticket)
    _require(t, "close", actor)
    fields = ["status", "closed_at"]
    if satisfaction is not None:
        if actor.pk != t.requester_id or not conf.satisfaction(t.entity_id):
            raise ValidationError({"satisfaction": [_("Only the requester rates the service.")]})
        if not 1 <= int(satisfaction) <= 5:
            raise ValidationError({"satisfaction": [_("Give a rating from 1 to 5.")]})
        t.satisfaction, t.satisfaction_comment = int(satisfaction), comment.strip()[:500]
        fields += ["satisfaction", "satisfaction_comment"]
    t.status, t.closed_at = S.CLOSED, timezone.now()
    _save(t, actor, fields)
    _log(t, actor, events.TICKET_CLOSED, satisfaction=t.satisfaction)
    events.emit(events.TICKET_CLOSED, **events.ticket_payload(t, actor))
    return t


@transaction.atomic
def reopen_ticket(*, actor, ticket: Ticket, reason: str) -> Ticket:
    """A08 — from resolved, or closed for less than P04 days (RG09)."""
    t = _locked(ticket)
    _require(t, "reopen", actor)
    if not (reason or "").strip():
        raise ValidationError({"reason": [_("Say why the problem is not solved.")]})
    t.status, t.resolved_at, t.closed_at, t.reopen_count = S.IN_PROGRESS, None, None, t.reopen_count + 1
    t.satisfaction, t.satisfaction_comment = None, ""
    _save(t, actor, ["status", "resolved_at", "closed_at", "reopen_count", "satisfaction", "satisfaction_comment"])
    _add_comment(t, actor, reason.strip(), internal=False)
    _log(t, actor, events.TICKET_REOPENED, reason=reason.strip())
    events.emit(events.TICKET_REOPENED, **events.ticket_payload(t, actor))
    return t


@transaction.atomic
def cancel_ticket(*, actor, ticket: Ticket, reason: str) -> Ticket:
    """A10 — never deleted."""
    t = _locked(ticket)
    _require(t, "cancel", actor)
    if not (reason or "").strip():
        raise ValidationError({"reason": [_("Give the reason for cancelling.")]})
    t.status, t.cancel_reason = S.CANCELLED, reason.strip()
    _save(t, actor, ["status", "cancel_reason"])
    _log(t, actor, events.TICKET_CANCELLED, reason=t.cancel_reason)
    events.emit(events.TICKET_CANCELLED, **events.ticket_payload(t, actor))
    return t


def auto_close(*, now: dt.datetime | None = None) -> int:
    """A09 — RG09: resolved tickets older than P03 days are closed."""
    now = now or timezone.now()
    count = 0
    for t in Ticket.objects.filter(status=S.RESOLVED).only("id", "entity_id", "resolved_at"):
        days = conf.auto_close_days(t.entity_id)
        if not days or not t.resolved_at or t.resolved_at > now - dt.timedelta(days=days):
            continue
        with transaction.atomic():
            t = _locked(t)
            if t.status != S.RESOLVED:
                continue
            t.status, t.closed_at = S.CLOSED, now
            t.save(update_fields=["status", "closed_at", "updated_at"])
            _log(t, None, events.TICKET_CLOSED, automatic=True)
            events.emit(events.TICKET_CLOSED, **events.ticket_payload(t, None, automatic=True))
            count += 1
    logger.info("auto-closed %s ticket(s)", count)
    return count


__all__ = ["add_comment", "assign_ticket", "auto_close", "cancel_ticket", "close_ticket", "create_ticket",
           "is_agent", "priority_of", "reopen_ticket", "resolve_ticket", "resume_ticket", "start_ticket",
           "wait_ticket"]
