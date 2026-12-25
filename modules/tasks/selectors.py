"""Reads of tasks: visibility, filters, board, allowed actions (A09, A10), and actor roles."""
from __future__ import annotations

from django.db.models import Q, QuerySet
from django.utils import timezone

from omni.core.activation import exclude_disabled, is_enabled
from omni.core.permissions import filter_queryset, has_perm

from . import permissions as perms
from .models import Task


def visible_tasks(user) -> QuerySet[Task]:
    """Rights scope (entity or unit) plus, always, the tasks one created or is assigned to."""
    qs = Task.objects.select_related("assignee", "unit", "parent", "created_by")
    scoped = filter_queryset(qs, user, perms.VIEW, unit_field="unit_id")
    if not user.is_authenticated:
        return scoped
    own = qs.filter(Q(pk__in=scoped.values("pk")) | Q(assignee_id=user.pk) | Q(created_by_id=user.pk))
    return exclude_disabled(own, "tasks")      # module 3: own tasks hidden where Tasks is off


def user_unit_ids(user, entity_id: int) -> list[int]:
    from omni.core.models import Assignment
    today = timezone.localdate()
    return list(Assignment.objects.filter(user_id=user.pk, position__unit__entity_id=entity_id, starts_on__lte=today)
                .filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today))
                .values_list("position__unit_id", flat=True))


def filter_tasks(qs: QuerySet[Task], params, user) -> QuerySet[Task]:
    """`mine` = assigned to me; `unit` = my units' tasks; `all` = everything visible."""
    entity = params.get("entity")
    if entity:
        qs = qs.filter(entity_id=entity)
    scope = params.get("scope", "all")
    if scope == "mine":
        qs = qs.filter(assignee_id=user.pk)
    elif scope == "unit" and entity:
        qs = qs.filter(unit_id__in=user_unit_ids(user, int(entity)))
    state = params.get("state", "open")
    if state == "open":
        qs = qs.filter(status__in=Task.OPEN)
    elif state == "closed":
        qs = qs.exclude(status__in=Task.OPEN)
    if status := params.get("status"):
        qs = qs.filter(status__in=status.split(","))
    if parent := params.get("parent_id"):
        qs = qs.filter(parent_id=parent)
    elif params.get("top") == "true":
        qs = qs.filter(parent__isnull=True)
    if params.get("source_type") and params.get("source_id"):
        qs = qs.filter(source_type=params["source_type"], source_id=params["source_id"])
    if params.get("overdue") == "true":
        qs = qs.filter(status__in=Task.OPEN, due_on__lt=timezone.localdate())
    if q := (params.get("q") or "").strip():
        qs = qs.filter(Q(title__icontains=q) | Q(source_label__icontains=q))
    ordering = params.get("ordering") or "due_on,-created_at"
    allowed = {"due_on", "-due_on", "created_at", "-created_at", "priority", "-priority", "title"}
    return qs.order_by(*[o for o in ordering.split(",") if o in allowed] or ["due_on"])


# ── Roles: rights of the position, or being the author / the assignee ─────────────────────
def is_assignee(user, task: Task) -> bool:
    return bool(user.is_authenticated and task.assignee_id == user.pk)


def is_author(user, task: Task) -> bool:
    return bool(user.is_authenticated and task.created_by_id == user.pk)


def can_change(user, task: Task) -> bool:
    return has_perm(user, perms.CHANGE, entity_id=task.entity_id, unit_id=task.unit_id)


def can_assign(user, task: Task) -> bool:
    return has_perm(user, perms.ASSIGN, entity_id=task.entity_id, unit_id=task.unit_id)


def allowed_actions(user, task: Task, cache: dict | None = None) -> list[str]:
    """Actions the user can do now. `cache` (one dict per request) keeps lists free of N+1."""
    cache = {} if cache is None else cache
    if not is_enabled("tasks", task.entity_id):
        return []

    def memo(key, compute):
        if key not in cache:
            cache[key] = compute()
        return cache[key]

    def perm(p: str) -> bool:
        return memo((p, task.entity_id, task.unit_id),
                    lambda: has_perm(user, p, entity_id=task.entity_id, unit_id=task.unit_id))

    change, mine, author = perm(perms.CHANGE), is_assignee(user, task), is_author(user, task)
    my_units = memo(("units", task.entity_id), lambda: user_unit_ids(user, task.entity_id))
    takeable = task.assignee_id is None and task.unit_id in my_units  # unassigned task of my unit
    open_ = task.is_open
    rules = {
        "start": task.status == Task.Status.TODO and (change or mine or takeable),
        "complete": open_ and (change or mine),
        "cancel": open_ and (change or author),
        "reopen": not open_ and (change or mine or author),
        "assign": open_ and perm(perms.ASSIGN),
        "update": open_ and (change or mine or author),
        "add_subtask": open_ and task.parent_id is None and memo(
            ("add", task.entity_id), lambda: has_perm(user, perms.ADD, entity_id=task.entity_id)),
    }
    return [a for a, ok in rules.items() if ok]
