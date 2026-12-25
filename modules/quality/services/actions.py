"""Actions (F05, F06, F07, F10)."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import ensure_enabled, is_enabled
from omni.core.errors import InvalidTransition
from omni.core.models import Entity
from omni.core.permissions import PermissionDenied, ensure_perm, entity_members
from omni.core.sequences import next_number

from .. import events
from .. import permissions as perms
from .. import settings as conf
from ..models import Action, NonConformity, Process
from ..selectors import handles
from . import nonconformities as ncs
from ._common import log, required, save

A = Action.Status


def _payload(a: Action, actor, **extra) -> dict:
    return {"id": str(a.id), "number": a.number, "entity_id": a.entity_id, "status": a.status,
            "nonconformity_id": str(a.nonconformity_id) if a.nonconformity_id else None,
            "actor_id": getattr(actor, "pk", None), "link": f"/quality/actions?focus={a.id}", **extra}


@transaction.atomic
def create_action(*, actor, entity_id: int, title: str, owner_id: int, kind: str = Action.Kind.CORRECTIVE,
                  nonconformity: NonConformity | None = None, process_id=None, description: str = "",
                  due_on: dt.date | None = None, system: bool = False) -> Action:
    """A04 — F05; RG02 for an NC, RG08 due date, P05 task. `system=True`: from a review decision (already checked)."""
    ensure_enabled("quality", entity_id)
    if nonconformity is not None:
        nonconformity = NonConformity.objects.select_for_update().select_related("process").get(pk=nonconformity.pk)
        if nonconformity.entity_id != entity_id:
            raise ValidationError({"nonconformity": [_("Wrong entity.")]})
        if not system and not handles(actor, nonconformity):
            raise PermissionDenied(perms.HANDLE)
        ncs.check_can_plan(nonconformity)
    elif not system:
        ensure_perm(actor, perms.MANAGE, entity_id=entity_id)
    if kind not in Action.Kind.values:
        raise ValidationError({"kind": [_("Unknown kind.")]})
    if kind == Action.Kind.CORRECTIVE and nonconformity is None:
        raise ValidationError({"kind": [_("A corrective action belongs to a non-conformity.")]})
    if owner_id not in {u.pk for u in entity_members(entity_id)}:
        raise ValidationError({"owner_id": [_("Choose a member of the entity.")]})
    process = Process.objects.filter(pk=process_id, entity_id=entity_id).first() if process_id else \
        (nonconformity.process if nonconformity else None)
    today = timezone.localdate()
    due_on = due_on or today + dt.timedelta(days=conf.default_days(entity_id))
    if due_on < today:
        raise ValidationError({"due_on": [_("The due date is in the past.")]})
    entity = Entity.objects.get(pk=entity_id)
    a = Action(entity=entity, kind=kind, nonconformity=nonconformity, process=process,
               title=required(title, "title", _("Give a title.")), description=description, owner_id=owner_id,
               due_on=due_on, created_by=actor, updated_by=actor)
    a.number = next_number(name="quality.action", pattern=conf.pattern(entity, "action"), entity=entity, on=today,
                           reset="yearly")
    a.save()
    _create_task(a, actor)
    log(a, actor, events.ACTION_ASSIGNED, owner_id=owner_id, kind=kind)
    events.emit(events.ACTION_ASSIGNED, **_payload(
        a, actor, recipient_ids=[owner_id] if owner_id != actor.pk else [],
        title=_("Action %(n)s for you: %(t)s (due %(d)s)") % {"n": a.number, "t": a.title, "d": a.due_on}))
    if nonconformity is not None:
        ncs.refresh_status(nonconformity, actor)
    return a


def _create_task(a: Action, actor) -> None:
    """P05 — a task (module 12) for the owner."""
    if not conf.create_task(a.entity_id) or not is_enabled("tasks", a.entity_id):
        return
    from modules.tasks.services.task import create_task
    task = create_task(actor=actor, entity_id=a.entity_id, title=f"{a.number} — {a.title}"[:200],
                       assignee_id=a.owner_id, due_on=a.due_on, source=("quality.action", str(a.id), a.number),
                       system=True)
    a.task_id = task.id
    a.save(update_fields=["task_id"])


def _complete_task(a: Action, actor) -> None:
    if not a.task_id or not is_enabled("tasks", a.entity_id):
        return
    from modules.tasks.models import Task
    from modules.tasks.services.task import complete_task
    task = Task.objects.filter(pk=a.task_id, status__in=Task.OPEN).first()
    if task is not None:
        complete_task(task=task, actor=actor, system=True)


def _locked(a: Action) -> Action:
    return Action.objects.select_for_update().select_related("nonconformity__process").get(pk=a.pk)


def _may_run(actor, a: Action) -> None:
    if a.owner_id == actor.pk:
        return
    if a.nonconformity_id and handles(actor, a.nonconformity):
        return
    ensure_perm(actor, perms.MANAGE, entity_id=a.entity_id)


@transaction.atomic
def start_action(*, actor, action: Action) -> Action:
    """A05."""
    a = _locked(action)
    _may_run(actor, a)
    if a.status != A.PLANNED:
        raise InvalidTransition(a.status, A.IN_PROGRESS)
    a.status = A.IN_PROGRESS
    save(a, actor, ["status"])
    log(a, actor, "quality.action_started")
    return a


@transaction.atomic
def complete_action(*, actor, action: Action, result: str) -> Action:
    """A06 — F06; report mandatory; may move the NC to verification (RG03)."""
    a = _locked(action)
    _may_run(actor, a)
    if a.status not in Action.OPEN:
        raise InvalidTransition(a.status, A.DONE)
    a.result = required(result, "result", _("Describe what was done."))
    a.status, a.done_at = A.DONE, timezone.now()
    save(a, actor, ["status", "result", "done_at"])
    _complete_task(a, actor)
    log(a, actor, events.ACTION_DONE)
    events.emit(events.ACTION_DONE, **_payload(a, actor))
    if a.nonconformity_id:
        ncs.refresh_status(a.nonconformity, actor)
    return a


@transaction.atomic
def verify_action(*, actor, action: Action, effective: bool, comment: str) -> Action:
    """A07 — F07; RG04 separation of duties; RG05 closure or reopening."""
    a = _locked(action)
    ensure_perm(actor, perms.VERIFY, entity_id=a.entity_id)
    if a.owner_id == actor.pk:
        raise PermissionDenied("quality.verify:own_action")
    if a.status != A.DONE:
        raise InvalidTransition(a.status, A.VERIFIED)
    a.verification_comment = required(comment, "comment", _("Explain the verdict."))
    a.status, a.effective, a.verified_by, a.verified_at = A.VERIFIED, bool(effective), actor, timezone.now()
    save(a, actor, ["status", "effective", "verified_by", "verified_at", "verification_comment"])
    log(a, actor, events.ACTION_VERIFIED, effective=a.effective)
    events.emit(events.ACTION_VERIFIED, **_payload(a, actor, effective=a.effective))
    if a.nonconformity_id:
        ncs.refresh_status(a.nonconformity, actor)
    return a


@transaction.atomic
def cancel_action(*, actor, action: Action, reason: str) -> Action:
    a = _locked(action)
    if not (a.nonconformity_id and handles(actor, a.nonconformity)):
        ensure_perm(actor, perms.MANAGE, entity_id=a.entity_id)
    if a.status not in Action.OPEN:
        raise InvalidTransition(a.status, A.CANCELLED)
    a.cancel_reason = required(reason, "reason", _("Give the reason."))
    a.status = A.CANCELLED
    save(a, actor, ["status", "cancel_reason"])
    _complete_task(a, actor)
    log(a, actor, "quality.action_cancelled", reason=a.cancel_reason)
    if a.nonconformity_id:
        ncs.refresh_status(a.nonconformity, actor)
    return a


def cancel_open_actions(nc: NonConformity, actor, reason: str) -> None:
    for a in nc.actions.filter(status__in=Action.OPEN).select_for_update():
        a.status, a.cancel_reason = A.CANCELLED, reason
        save(a, actor, ["status", "cancel_reason"])
        _complete_task(a, actor)


def remind_overdue(today: dt.date | None = None) -> int:
    """A10 — F10; N03 at most every P07 days per action."""
    today = today or timezone.localdate()
    n = 0
    for a in Action.objects.filter(status__in=Action.OPEN, due_on__lt=today):
        every = conf.reminder_every_days(a.entity_id)
        if a.last_reminded_on and (today - a.last_reminded_on).days < every:
            continue
        with transaction.atomic():
            a.last_reminded_on = today
            a.save(update_fields=["last_reminded_on"])
            events.emit(events.ACTION_OVERDUE, **_payload(
                a, None, recipient_ids=[a.owner_id],
                title=_("Action %(n)s is overdue (due %(d)s)") % {"n": a.number, "d": a.due_on}))
        n += 1
    return n


__all__ = ["create_action", "start_action", "complete_action", "verify_action", "cancel_action",
           "remind_overdue"]
