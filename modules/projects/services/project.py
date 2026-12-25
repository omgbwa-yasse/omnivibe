"""Business rules of module 13 (docs/02-activites.md, docs/03-etats.md).

One function per activity and per transition; views and add-ons never change a project, a
milestone, a member, a task link or a budget entry without going through here.
"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal, InvalidOperation
from typing import Any

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit, sequences
from omni.core.activation import ensure_enabled
from omni.core.errors import InvalidTransition
from omni.core.models import Entity, Unit
from omni.core.permissions import accessible_entities, ensure_perm

from .. import events
from .. import permissions as perms
from ..models import BudgetEntry, Milestone, Project, ProjectMember, ProjectTask
from ..selectors import open_task_count, spent_amount
from ..settings import number_pattern, warn_overrun

S = Project.Status
M = Milestone.Status
EDITABLE = ("name", "description", "start_date", "end_date", "manager_id", "carrying_unit_id")
SEQUENCE = "projects.project"


# ── Helpers ───────────────────────────────────────────────────────────────────────────────
def _locked(project: Project) -> Project:
    return Project.objects.select_for_update().get(pk=project.pk)


def _save(project: Project, actor, fields: list[str]) -> None:
    project.updated_by = actor if getattr(actor, "is_authenticated", False) else None
    project.save(update_fields=[*fields, "updated_by", "updated_at"])


def _name(value: str, field: str = "name") -> str:
    value = (value or "").strip()
    if not value:
        raise ValidationError({field: [_("This field is required.")]})
    return value


def _dates(start: dt.date, end: dt.date) -> None:
    if end < start:
        raise ValidationError({"end_date": [_("The planned end must be on or after the start date.")]})


def _entity(entity_id: int) -> Entity:
    entity = Entity.objects.filter(pk=entity_id).first()
    if entity is None:
        raise ValidationError({"entity_id": [_("Unknown entity.")]})
    return entity


def _manager(entity_id: int, user_id: int):
    user = get_user_model().objects.filter(pk=user_id, is_active=True).first()
    if user is None:
        raise ValidationError({"manager_id": [_("Choose an active user.")]})
    if not user.is_superuser and not accessible_entities(user).filter(pk=entity_id).exists():
        raise ValidationError({"manager_id": [_("The project manager must belong to the entity.")]})
    return user


def _unit(entity_id: int, unit_id: int | None) -> Unit | None:
    if not unit_id:
        return None
    unit = Unit.objects.filter(pk=unit_id).first()
    if unit is None or unit.entity_id != entity_id:
        raise ValidationError({"carrying_unit_id": [_("Choose a unit of this entity.")]})
    return unit


def _amount(value: Any, field: str = "budget_amount") -> Decimal:
    try:
        amount = Decimal(str(value if value is not None else "0"))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError({field: [_("Enter a valid amount.")]}) from None
    if amount < 0:
        raise ValidationError({field: [_("The amount cannot be negative.")]})
    return amount.quantize(Decimal("0.01"))


def _currency(value: str | None, entity: Entity) -> str:
    code = (value or entity.currency or "XAF").upper()
    if len(code) != 3 or not code.isalpha():
        raise ValidationError({"currency": [_("Enter a three-letter currency code.")]})
    return code


def _state(project: Project, action: str, allowed: tuple[str, ...]) -> None:
    if project.status not in allowed:
        raise InvalidTransition(project.status, action)


def _open(project: Project, action: str) -> None:
    _state(project, action, (S.DRAFT, S.ACTIVE, S.ON_HOLD))


# ── A01 / A02 / A03 / A04 ────────────────────────────────────────────────────────────────
@transaction.atomic
def create_project(*, actor, entity_id: int, name: str, start_date: dt.date, end_date: dt.date,
                   description: str = "", manager_id: int | None = None,
                   carrying_unit_id: int | None = None, budget_amount: Any = 0,
                   currency: str | None = None) -> Project:
    """A01 — Create a draft project with its generated code; the manager becomes a member."""
    ensure_enabled("projects", entity_id)
    ensure_perm(actor, perms.ADD, entity_id=entity_id)
    entity = _entity(entity_id)
    manager = _manager(entity_id, manager_id or actor.pk)
    unit = _unit(entity_id, carrying_unit_id)
    _dates(start_date, end_date)
    code = sequences.next_number(name=SEQUENCE, pattern=number_pattern(entity), entity=entity,
                                 on=start_date, reset="yearly")
    project = Project(entity_id=entity_id, code=code, name=_name(name), description=description or "",
                      start_date=start_date, end_date=end_date, manager=manager, carrying_unit=unit,
                      budget_amount=_amount(budget_amount), currency=_currency(currency, entity),
                      created_by=actor if getattr(actor, "is_authenticated", False) else None)
    project.updated_by = project.created_by
    project.save()
    ProjectMember.objects.create(project=project, user=manager, role=ProjectMember.Role.MANAGER)
    audit.log(actor=actor, action=events.CREATED, obj=project,
              data={"code": project.code, "name": project.name, "manager": manager.get_username()})
    events.emit(events.CREATED, **events.payload(project, actor))
    return project


@transaction.atomic
def update_project(*, project: Project, actor, changes: dict[str, Any]) -> Project:
    """A02 — Edit the descriptive fields of an open project."""
    project = _locked(project)
    _open(project, "update")
    ensure_perm(actor, perms.CHANGE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
    forbidden = sorted(set(changes) - set(EDITABLE))
    if forbidden:
        raise ValidationError({f: [_("This field cannot be changed.")] for f in forbidden})
    start = changes.get("start_date", project.start_date)
    end = changes.get("end_date", project.end_date)
    _dates(start, end)
    if "name" in changes:
        changes["name"] = _name(changes["name"])
    saved = list(changes)
    if "manager_id" in changes:
        manager = _manager(project.entity_id, changes.pop("manager_id"))
        _set_manager(project, manager)
        saved = [f for f in saved if f != "manager_id"] + ["manager"]
    if "carrying_unit_id" in changes:
        changes["carrying_unit_id"] = getattr(_unit(project.entity_id, changes["carrying_unit_id"]), "pk", None)
    for field, value in changes.items():
        setattr(project, field, value)
    _save(project, actor, saved)
    audit.log(actor=actor, action="project.updated", obj=project, data={"updated": saved})
    return project


def _set_manager(project: Project, manager) -> None:
    """One manager: the previous manager stays a plain member, the new one is a manager member."""
    ProjectMember.objects.filter(project=project, role=ProjectMember.Role.MANAGER).exclude(
        user=manager).update(role=ProjectMember.Role.MEMBER)
    ProjectMember.objects.update_or_create(project=project, user=manager,
                                           defaults={"role": ProjectMember.Role.MANAGER})
    project.manager = manager


@transaction.atomic
def set_budget(*, project: Project, actor, budget_amount: Any, currency: str | None = None) -> Project:
    """A02 — Define the planned budget (right `change_budget`)."""
    project = _locked(project)
    _open(project, "set_budget")
    ensure_perm(actor, perms.CHANGE_BUDGET, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
    entity = _entity(project.entity_id)
    project.budget_amount = _amount(budget_amount)
    if currency:
        project.currency = _currency(currency, entity)
    _save(project, actor, ["budget_amount", "currency"])
    audit.log(actor=actor, action=events.BUDGET_UPDATED, obj=project,
              data={"budget_amount": str(project.budget_amount), "currency": project.currency})
    events.emit(events.BUDGET_UPDATED, **events.payload(project, actor))
    _warn_if_overrun(project, actor)
    return project


@transaction.atomic
def activate_project(*, project: Project, actor) -> Project:
    """A04 — Start the project (draft → active)."""
    project = _locked(project)
    _state(project, "activate", (S.DRAFT,))
    ensure_perm(actor, perms.CHANGE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
    if not project.manager.is_active:
        raise ValidationError({"manager_id": [_("The project manager is no longer active.")]})
    project.status = S.ACTIVE
    _save(project, actor, ["status"])
    audit.log(actor=actor, action=events.ACTIVATED, obj=project)
    events.emit(events.ACTIVATED, **events.payload(project, actor))
    return project


# ── A03 — members ────────────────────────────────────────────────────────────────────────
@transaction.atomic
def add_member(*, project: Project, actor, user_id: int, role: str = ProjectMember.Role.MEMBER) -> ProjectMember:
    """A03 — Add or re-role a member of an open project."""
    project = _locked(project)
    _open(project, "add_member")
    ensure_perm(actor, perms.CHANGE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
    user = _manager(project.entity_id, user_id)
    if role not in ProjectMember.Role.values:
        raise ValidationError({"role": [_("Unknown role.")]})
    if role == ProjectMember.Role.MANAGER:
        _set_manager(project, user)
        _save(project, actor, ["manager"])
        member = ProjectMember.objects.get(project=project, user=user)
    else:
        member, _created = ProjectMember.objects.update_or_create(
            project=project, user=user, defaults={"role": role})
    audit.log(actor=actor, action="project.member_added", obj=project,
              data={"user": user.get_username(), "role": member.role})
    return member


@transaction.atomic
def remove_member(*, project: Project, actor, user_id: int) -> Project:
    """A03 — Remove a member; the project manager cannot be removed (change the manager first)."""
    project = _locked(project)
    _open(project, "remove_member")
    ensure_perm(actor, perms.CHANGE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
    if user_id == project.manager_id:
        raise ValidationError({"user_id": [_("Change the project manager before removing them.")]})
    member = ProjectMember.objects.filter(project=project, user_id=user_id).first()
    if member is None:
        raise ValidationError({"user_id": [_("This user is not a member of the project.")]})
    member.delete()
    audit.log(actor=actor, action="project.member_removed", obj=project, data={"user_id": user_id})
    return project


# ── A05 / A07 — milestones ───────────────────────────────────────────────────────────────
@transaction.atomic
def create_milestone(*, project: Project, actor, name: str, due_date: dt.date,
                     order: int | None = None) -> Milestone:
    """A05 — Add a milestone; the order defaults to the end of the list."""
    project = _locked(project)
    _open(project, "create_milestone")
    ensure_perm(actor, perms.CHANGE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
    if due_date < project.start_date:
        raise ValidationError({"due_date": [_("The due date cannot precede the project start.")]})
    if order is None:
        last = project.milestones.order_by("-order").values_list("order", flat=True).first() or 0
        order = last + 1
    if project.milestones.filter(order=order).exists():
        raise ValidationError({"order": [_("This order is already used by another milestone.")]})
    milestone = Milestone.objects.create(project=project, name=_name(name), due_date=due_date, order=order)
    audit.log(actor=actor, action="project.milestone_created", obj=project,
              data={"milestone": milestone.name, "due_date": str(due_date)})
    return milestone


@transaction.atomic
def update_milestone(*, milestone: Milestone, actor, changes: dict[str, Any]) -> Milestone:
    """A05 — Correct a milestone of an open project."""
    project = _locked(milestone.project)
    _open(project, "update_milestone")
    ensure_perm(actor, perms.CHANGE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
    allowed = {"name", "due_date", "order"}
    forbidden = sorted(set(changes) - allowed)
    if forbidden:
        raise ValidationError({f: [_("This field cannot be changed.")] for f in forbidden})
    if "name" in changes:
        changes["name"] = _name(changes["name"])
    due = changes.get("due_date", milestone.due_date)
    if due < project.start_date:
        raise ValidationError({"due_date": [_("The due date cannot precede the project start.")]})
    if "order" in changes and changes["order"] != milestone.order and project.milestones.filter(
            order=changes["order"]).exclude(pk=milestone.pk).exists():
        raise ValidationError({"order": [_("This order is already used by another milestone.")]})
    for field, value in changes.items():
        setattr(milestone, field, value)
    milestone.save(update_fields=list(changes))
    audit.log(actor=actor, action="project.milestone_updated", obj=project,
              data={"milestone": milestone.name, "updated": list(changes)})
    return milestone


@transaction.atomic
def reorder_milestones(*, project: Project, actor, milestone_ids: list) -> list[Milestone]:
    """A07 — Give a contiguous order 1..n to every milestone of the project."""
    project = _locked(project)
    _open(project, "reorder_milestones")
    ensure_perm(actor, perms.CHANGE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
    current = list(project.milestones.order_by("order"))
    if sorted(str(m.pk) for m in current) != sorted(str(pk) for pk in milestone_ids):
        raise ValidationError({"milestone_ids": [_("The list must contain every milestone exactly once.")]})
    by_id = {str(m.pk): m for m in current}
    # Two phases (temporary high orders) so the unique (project, order) constraint never collides.
    offset = max((m.order for m in current), default=0) + len(current) + 1
    for index, pk in enumerate(milestone_ids, start=1):
        by_id[str(pk)].order = offset + index
        by_id[str(pk)].save(update_fields=["order"])
    for index, pk in enumerate(milestone_ids, start=1):
        by_id[str(pk)].order = index
    for milestone in by_id.values():
        milestone.save(update_fields=["order"])
    audit.log(actor=actor, action="project.milestones_reordered", obj=project,
              data={"order": [str(pk) for pk in milestone_ids]})
    return list(project.milestones.order_by("order"))


@transaction.atomic
def mark_milestone(*, milestone: Milestone, actor, status: str) -> Milestone:
    """A06 — Mark reached or missed (corrections follow docs/03-etats.md)."""
    project = _locked(milestone.project)
    ensure_perm(actor, perms.CHANGE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
    if status not in (M.REACHED, M.MISSED):
        raise ValidationError({"status": [_("Choose reached or missed.")]})
    if status == M.REACHED:
        if milestone.status == M.REACHED:
            raise InvalidTransition(milestone.status, "mark_reached")
        if project.status not in (S.ACTIVE, S.ON_HOLD):
            raise InvalidTransition(project.status, "mark_reached")
        milestone.status, milestone.reached_at = M.REACHED, timezone.now()
        event = events.MILESTONE_REACHED
    else:
        if milestone.status != M.PENDING:
            raise InvalidTransition(milestone.status, "mark_missed")
        if milestone.due_date >= timezone.localdate():
            raise ValidationError({"status": [_("A milestone can only be missed after its due date.")]})
        if not project.is_open:
            raise InvalidTransition(project.status, "mark_missed")
        milestone.status = M.MISSED
        event = events.MILESTONE_MISSED
    milestone.save(update_fields=["status", "reached_at"])
    audit.log(actor=actor, action=event, obj=project,
              data={"milestone": milestone.name, "status": milestone.status})
    events.emit(event, **events.payload(project, actor, milestone_id=str(milestone.pk)))
    return milestone


# ── A06 — tasks ──────────────────────────────────────────────────────────────────────────
@transaction.atomic
def link_task(*, project: Project, actor, task_id, milestone_id=None) -> ProjectTask:
    """A06 — Link an existing task of the same entity; the task itself is never modified."""
    from modules.tasks.models import Task

    project = _locked(project)
    _open(project, "link_task")
    ensure_perm(actor, perms.CHANGE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
    task = Task.objects.filter(pk=task_id, entity_id=project.entity_id).first()
    if task is None:
        raise ValidationError({"task_id": [_("Choose a task of this entity.")]})
    if ProjectTask.objects.filter(task=task).exists():
        raise ValidationError({"task_id": [_("This task is already linked to a project.")]})
    milestone = _milestone_of(project, milestone_id)
    link = ProjectTask.objects.create(project=project, task=task, milestone=milestone)
    audit.log(actor=actor, action="project.task_linked", obj=project,
              data={"task": str(task.pk), "milestone": milestone.name if milestone else None})
    return link


@transaction.atomic
def create_task(*, project: Project, actor, title: str, description: str = "", due_on=None,
                assignee_id: int | None = None, unit_id: int | None = None, priority: str = "normal",
                milestone_id=None) -> ProjectTask:
    """A06 — Create a task through module 12, then link it (the task service keeps its own rights)."""
    from modules.tasks.services import task as task_svc

    project = _locked(project)
    _open(project, "create_task")
    ensure_perm(actor, perms.CHANGE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
    milestone = _milestone_of(project, milestone_id)
    task = task_svc.create_task(actor=actor, entity_id=project.entity_id, title=title, description=description,
                                priority=priority, due_on=due_on, assignee_id=assignee_id,
                                unit_id=unit_id or project.carrying_unit_id,
                                source=("projects.project", str(project.pk), project.code))
    link = ProjectTask.objects.create(project=project, task=task, milestone=milestone)
    audit.log(actor=actor, action="project.task_linked", obj=project, data={"task": str(task.pk)})
    return link


@transaction.atomic
def unlink_task(*, link: ProjectTask, actor) -> Project:
    """A06 — Remove the link only; the task of module 12 stays untouched."""
    project = _locked(link.project)
    _open(project, "unlink_task")
    ensure_perm(actor, perms.CHANGE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
    task_id = str(link.task_id)
    link.delete()
    audit.log(actor=actor, action="project.task_unlinked", obj=project, data={"task": task_id})
    return project


def _milestone_of(project: Project, milestone_id) -> Milestone | None:
    if not milestone_id:
        return None
    milestone = project.milestones.filter(pk=milestone_id).first()
    if milestone is None:
        raise ValidationError({"milestone_id": [_("Choose a milestone of this project.")]})
    return milestone


# ── A09 / A10 — budget entries ───────────────────────────────────────────────────────────
@transaction.atomic
def record_expense(*, project: Project, actor, incurred_on: dt.date | None, label: str, amount: Any,
                   category: str = "") -> BudgetEntry:
    """A09 — Record a real expense; A10 — warn (never block) when the budget is exceeded."""
    project = _locked(project)
    _state(project, "record_expense", (S.DRAFT, S.ACTIVE, S.ON_HOLD))
    ensure_perm(actor, perms.CHANGE_BUDGET, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
    value = _amount(amount, "amount")
    if value <= 0:
        raise ValidationError({"amount": [_("The amount must be greater than zero.")]})
    entry = BudgetEntry.objects.create(project=project, incurred_on=incurred_on or timezone.localdate(),
                                       label=_name(label, "label"), amount=value, category=category or "",
                                       entered_by=actor)
    audit.log(actor=actor, action=events.BUDGET_UPDATED, obj=project,
              data={"entry": str(entry.pk), "amount": str(value), "label": entry.label})
    events.emit(events.BUDGET_UPDATED, **events.payload(project, actor))
    _warn_if_overrun(project, actor)
    return entry


def _warn_if_overrun(project: Project, actor) -> None:
    if warn_overrun(project.entity_id) and spent_amount(project) > project.budget_amount:
        events.emit(events.BUDGET_OVERRUN, **events.payload(
            project, actor, spent=str(spent_amount(project)), budget=str(project.budget_amount)))


# ── A11 / A12 — pause and resume ─────────────────────────────────────────────────────────
@transaction.atomic
def hold_project(*, project: Project, actor, reason: str) -> Project:
    """A11 — Put an active project on hold (reason required)."""
    project = _locked(project)
    _state(project, "hold", (S.ACTIVE,))
    ensure_perm(actor, perms.CHANGE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
    project.status, project.hold_reason = S.ON_HOLD, _name(reason, "reason")
    _save(project, actor, ["status", "hold_reason"])
    audit.log(actor=actor, action=events.ON_HOLD, obj=project, data={"reason": project.hold_reason})
    events.emit(events.ON_HOLD, **events.payload(project, actor))
    return project


@transaction.atomic
def resume_project(*, project: Project, actor) -> Project:
    """A12 — Resume a project on hold."""
    project = _locked(project)
    _state(project, "resume", (S.ON_HOLD,))
    ensure_perm(actor, perms.CHANGE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
    project.status, project.hold_reason = S.ACTIVE, ""
    _save(project, actor, ["status", "hold_reason"])
    audit.log(actor=actor, action=events.RESUMED, obj=project)
    events.emit(events.RESUMED, **events.payload(project, actor))
    return project


# ── A13 / A14 — close and cancel ─────────────────────────────────────────────────────────
@transaction.atomic
def close_project(*, project: Project, actor) -> Project:
    """A13 — Close an active project once no linked task is open; definitive in MVP."""
    project = _locked(project)
    _state(project, "close", (S.ACTIVE,))
    ensure_perm(actor, perms.CLOSE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
    if open_task_count(project):
        raise ValidationError({"status": [_("Finish or cancel the open tasks before closing the project.")]})
    project.status, project.closed_at = S.CLOSED, timezone.now()
    _save(project, actor, ["status", "closed_at"])
    audit.log(actor=actor, action=events.CLOSED, obj=project)
    events.emit(events.CLOSED, **events.payload(project, actor))
    return project


@transaction.atomic
def cancel_project(*, project: Project, actor, reason: str) -> Project:
    """A14 — Cancel the project and its open tasks, through the public service of module 12."""
    from modules.tasks.services import task as task_svc

    project = _locked(project)
    _state(project, "cancel", (S.DRAFT, S.ACTIVE, S.ON_HOLD))
    ensure_perm(actor, perms.CLOSE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
    reason = _name(reason, "reason")
    for link in ProjectTask.objects.filter(project=project).select_related("task"):
        if link.task.is_open:
            task_svc.cancel_task(task=link.task, actor=actor,
                                 reason=_("Project cancelled: %(reason)s") % {"reason": reason})
    project.status, project.cancel_reason, project.cancelled_at = S.CANCELLED, reason, timezone.now()
    _save(project, actor, ["status", "cancel_reason", "cancelled_at"])
    audit.log(actor=actor, action=events.CANCELLED, obj=project, data={"reason": reason})
    events.emit(events.CANCELLED, **events.payload(project, actor))
    return project
