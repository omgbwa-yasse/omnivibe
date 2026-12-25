"""Business logic of tasks: one function per activity (docs/04-activites.md) and per transition
(docs/05-etats.md). Views and add-ons never change a task without going through here.
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.activation import ensure_enabled
from omni.core.errors import InvalidTransition
from omni.core.models import Unit
from omni.core.permissions import PermissionDenied, ensure_perm, entity_members

from .. import events
from .. import permissions as perms
from ..models import Task
from ..selectors import allowed_actions

S = Task.Status
EDITABLE_FIELDS = ("title", "description", "priority", "due_on")


def _locked(task: Task) -> Task:
    return Task.objects.select_for_update().get(pk=task.pk)


def _validate(task: Task) -> None:
    errors: dict[str, list[str]] = {}
    task.title = (task.title or "").strip()
    try:
        task.full_clean()
    except ValidationError as e:
        errors.update(e.message_dict)
    if task.unit_id and "unit" not in errors and not Unit.objects.filter(pk=task.unit_id,
                                                                        entity_id=task.entity_id).exists():
        errors["unit"] = [_("Choose a unit of this entity.")]
    if task.assignee_id and "assignee" not in errors and \
            not entity_members(task.entity_id).filter(pk=task.assignee_id).exists():
        errors["assignee"] = [_("This person holds no position in this entity.")]
    if errors:
        raise ValidationError(errors)


def _require(task: Task, action: str, user, *, system: bool = False) -> None:
    """State diagram ∩ rights (the same rules as the buttons, so they can never disagree)."""
    if system:
        return
    if action not in allowed_actions(user, task):
        raise (PermissionDenied(f"tasks.{action}") if _state_allows(task, action) else
               InvalidTransition(task.status, action))


def _state_allows(task: Task, action: str) -> bool:
    return {
        "start": task.status == S.TODO,
        "complete": task.is_open, "cancel": task.is_open, "assign": task.is_open, "update": task.is_open,
        "reopen": not task.is_open, "add_subtask": task.is_open and task.parent_id is None,
    }[action]


def _save(task: Task, actor, fields: list[str]) -> None:
    task.updated_by = actor if getattr(actor, "is_authenticated", False) else None
    task.save(update_fields=[*fields, "updated_by", "updated_at"])


# ── A01 / A02 ─────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def create_task(*, actor, entity_id: int, title: str, description: str = "", priority: str = Task.Priority.NORMAL,
                due_on: dt.date | None = None, assignee_id: int | None = None, unit_id: int | None = None,
                parent: Task | None = None, source: tuple[str, str, str] | None = None,
                system: bool = False) -> Task:
    """A01 — Create a task; A02 — with `parent`, a subtask (one level).

    `source` = (type, id, label) of the object of another module the task is about.
    `system=True` is reserved to add-ons reacting to an already authorized business event.
    """
    ensure_enabled("tasks", entity_id)  # module 3 (system tasks of add-ons too)
    if not system:
        ensure_perm(actor, perms.ADD, entity_id=entity_id)
        if assignee_id and assignee_id != actor.pk:
            ensure_perm(actor, perms.ASSIGN, entity_id=entity_id, unit_id=unit_id)
    if parent is not None:
        if parent.entity_id != entity_id:
            raise ValidationError({"parent": [_("The parent task belongs to another entity.")]})
        if parent.parent_id is not None or not parent.is_open:
            raise InvalidTransition(parent.status, "add_subtask")
    author = actor if getattr(actor, "is_authenticated", False) else None
    task = Task(entity_id=entity_id, title=title, description=description, priority=priority, due_on=due_on,
                assignee_id=assignee_id, unit_id=unit_id, parent=parent, created_by=author, updated_by=author)
    if source:
        task.source_type, task.source_id, task.source_label = source
    _validate(task)
    task.save()
    audit.log(actor=actor, action=events.CREATED, obj=task, data={"title": task.title, "system": system})
    events.emit(events.CREATED, **events.payload(task, actor))
    return task


# ── A03 ───────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def assign_task(*, task: Task, actor, assignee_id: int | None, unit_id: Any = "keep",
                system: bool = False) -> Task:
    """A03 — Assign or reassign to a person and/or a unit."""
    task = _locked(task)
    _require(task, "assign", actor, system=system)
    task.assignee_id = assignee_id
    if unit_id != "keep":
        task.unit_id = unit_id
    _validate(task)
    _save(task, actor, ["assignee", "unit"])
    audit.log(actor=actor, action=events.ASSIGNED, obj=task,
              data={"assignee": task.assignee.get_full_name() if task.assignee else None,
                    "unit": task.unit.name if task.unit else None})
    events.emit(events.ASSIGNED, **events.payload(task, actor))
    return task


# ── A04 ───────────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def update_task(*, task: Task, actor, changes: dict[str, Any]) -> Task:
    """A04 — Edit title, description, priority, due date."""
    task = _locked(task)
    _require(task, "update", actor)
    forbidden = sorted(set(changes) - set(EDITABLE_FIELDS))
    if forbidden:
        raise ValidationError({f: [_("This field cannot be changed.")] for f in forbidden})
    before = {f: getattr(task, f) for f in changes}
    for f, v in changes.items():
        setattr(task, f, v)
    _validate(task)
    changed = [f for f in changes if before[f] != getattr(task, f)]
    if changed:
        _save(task, actor, changed)
        audit.log(actor=actor, action=events.UPDATED, obj=task, data={"fields": changed})
        events.emit(events.UPDATED, **events.payload(task, actor))
    return task


# ── A05 / A06 / A07 / A08 ─────────────────────────────────────────────────────────────────
@transaction.atomic
def start_task(*, task: Task, actor) -> Task:
    """A05 — Take in charge; an unassigned task of my unit becomes mine."""
    task = _locked(task)
    _require(task, "start", actor)
    task.status = S.IN_PROGRESS
    fields = ["status"]
    if task.assignee_id is None:
        task.assignee_id = actor.pk
        fields.append("assignee")
    _save(task, actor, fields)
    audit.log(actor=actor, action=events.STARTED, obj=task)
    events.emit(events.STARTED, **events.payload(task, actor))
    return task


@transaction.atomic
def complete_task(*, task: Task, actor, system: bool = False) -> Task:
    """A06 — Complete; refused while a subtask is open."""
    task = _locked(task)
    _require(task, "complete", actor, system=system)
    if not task.is_open:
        raise InvalidTransition(task.status, "complete")
    if task.subtasks.filter(status__in=Task.OPEN).exists():
        raise ValidationError({"__all__": [_("Complete or cancel the subtasks first.")]})
    task.status, task.completed_at = S.DONE, timezone.now()
    _save(task, actor, ["status", "completed_at"])
    audit.log(actor=actor, action=events.COMPLETED, obj=task, data={"system": system})
    events.emit(events.COMPLETED, **events.payload(task, actor))
    return task


@transaction.atomic
def cancel_task(*, task: Task, actor, reason: str) -> Task:
    """A07 — Cancel with a reason (never delete). Open subtasks are cancelled with it."""
    task = _locked(task)
    _require(task, "cancel", actor)
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError({"cancel_reason": [_("Give the reason for cancelling.")]})
    for sub in task.subtasks.filter(status__in=Task.OPEN):
        sub.status, sub.cancel_reason = S.CANCELLED, reason
        _save(sub, actor, ["status", "cancel_reason"])
    task.status, task.cancel_reason = S.CANCELLED, reason
    _save(task, actor, ["status", "cancel_reason"])
    audit.log(actor=actor, action=events.CANCELLED, obj=task, data={"reason": reason})
    events.emit(events.CANCELLED, **events.payload(task, actor))
    return task


@transaction.atomic
def reopen_task(*, task: Task, actor) -> Task:
    """A08 — Reopen a done or cancelled task (its parent must be open)."""
    task = _locked(task)
    _require(task, "reopen", actor)
    if task.parent is not None and not task.parent.is_open:
        raise InvalidTransition(task.parent.status, "reopen")
    task.status, task.completed_at, task.cancel_reason = S.TODO, None, ""
    _save(task, actor, ["status", "completed_at", "cancel_reason"])
    audit.log(actor=actor, action=events.REOPENED, obj=task)
    events.emit(events.REOPENED, **events.payload(task, actor))
    return task
