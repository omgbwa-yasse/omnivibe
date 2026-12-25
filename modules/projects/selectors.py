"""Reads of module 13: visibility, progress, budget totals and allowed actions (docs/02-activites.md)."""
from __future__ import annotations

from decimal import Decimal

from django.db.models import Count, DecimalField, OuterRef, Q, QuerySet, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from omni.core.activation import exclude_disabled, is_enabled
from omni.core.permissions import filter_queryset, has_perm

from . import permissions as perms
from .models import BudgetEntry, Milestone, Project, ProjectTask

OPEN_TASK_STATES = ("todo", "in_progress")


def with_totals(qs: QuerySet[Project]) -> QuerySet[Project]:
    """One query per list: progress, open tasks, milestones and spent budget."""
    spent = (BudgetEntry.objects.filter(project_id=OuterRef("pk")).values("project_id")
             .annotate(total=Sum("amount")).values("total"))
    return qs.annotate(
        task_total=Count("task_links", filter=~Q(task_links__task__status="cancelled"), distinct=True),
        task_done=Count("task_links", filter=Q(task_links__task__status="done"), distinct=True),
        tasks_open=Count("task_links", filter=Q(task_links__task__status__in=OPEN_TASK_STATES), distinct=True),
        milestones_total=Count("milestones", distinct=True),
        milestones_reached=Count("milestones", filter=Q(milestones__status="reached"), distinct=True),
        spent=Coalesce(Subquery(spent, output_field=DecimalField(max_digits=14, decimal_places=2)),
                       Value(Decimal("0"))),
    )


def visible_projects(user) -> QuerySet[Project]:
    """Every agent of the entity sees the list; unit-scoped rights only reach projects of that unit."""
    qs = Project.objects.select_related("manager", "carrying_unit")
    return exclude_disabled(filter_queryset(qs, user, perms.VIEW, unit_field="carrying_unit_id"), "projects")


def filter_projects(qs: QuerySet[Project], params, user) -> QuerySet[Project]:
    entity = params.get("entity")
    if entity:
        qs = qs.filter(entity_id=entity)
    if status := params.get("status"):
        qs = qs.filter(status__in=status.split(","))
    if manager := params.get("manager_id"):
        qs = qs.filter(manager_id=manager)
    if unit := params.get("unit_id"):
        qs = qs.filter(carrying_unit_id=unit)
    if params.get("open") == "true":
        qs = qs.exclude(status__in=(Project.Status.CLOSED, Project.Status.CANCELLED))
    if q := (params.get("q") or "").strip():
        qs = qs.filter(Q(name__icontains=q) | Q(code__icontains=q) | Q(description__icontains=q))
    ordering = params.get("ordering") or "-created_at"
    allowed = {"created_at", "-created_at", "start_date", "-start_date", "end_date", "-end_date",
               "code", "-code", "name", "-name", "status", "-status"}
    return qs.order_by(*[o for o in ordering.split(",") if o in allowed] or ["-created_at"])


# ── Rights ───────────────────────────────────────────────────────────────────────────────
def can_view_budget(user, project: Project) -> bool:
    return has_perm(user, perms.VIEW_BUDGET, entity_id=project.entity_id, unit_id=project.carrying_unit_id)


def can_change_budget(user, project: Project) -> bool:
    return has_perm(user, perms.CHANGE_BUDGET, entity_id=project.entity_id, unit_id=project.carrying_unit_id)


def can_change(user, project: Project) -> bool:
    return has_perm(user, perms.CHANGE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)


def can_close(user, project: Project) -> bool:
    return has_perm(user, perms.CLOSE, entity_id=project.entity_id, unit_id=project.carrying_unit_id)


# ── Derived figures ──────────────────────────────────────────────────────────────────────
def progress(project: Project) -> int:
    """Percentage of done tasks; cancelled tasks are excluded (A08)."""
    total = getattr(project, "task_total", None)
    done = getattr(project, "task_done", None)
    if total is None:
        qs = ProjectTask.objects.filter(project=project).exclude(task__status="cancelled")
        total, done = qs.count(), qs.filter(task__status="done").count()
    total_i, done_i = int(total or 0), int(done or 0)
    return round(done_i * 100 / total_i) if total_i else 0


def open_task_count(project: Project) -> int:
    value = getattr(project, "tasks_open", None)
    if value is not None:
        return int(value)
    return ProjectTask.objects.filter(project=project, task__status__in=OPEN_TASK_STATES).count()


def spent_amount(project: Project) -> Decimal:
    value = getattr(project, "spent", None)
    if value is not None:
        return Decimal(value)
    return project.budget_entries.aggregate(total=Sum("amount"))["total"] or Decimal("0")


def budget_overrun(project: Project) -> bool:
    return spent_amount(project) > project.budget_amount


def milestone_is_late(milestone: Milestone) -> bool:
    return milestone.status == Milestone.Status.PENDING and milestone.due_date < timezone.localdate()


def milestone_actions(user, milestone: Milestone) -> list[str]:
    """Buttons of a milestone: edit, mark reached, mark missed (docs/03-etats.md)."""
    project = milestone.project
    if not project.is_open or not can_change(user, project):
        return []
    actions = ["update"]
    if milestone.status == Milestone.Status.PENDING:
        if project.status in (Project.Status.ACTIVE, Project.Status.ON_HOLD):
            actions.append("mark_reached")
        if milestone.due_date < timezone.localdate():
            actions.append("mark_missed")
    elif milestone.status == Milestone.Status.MISSED and project.status in (Project.Status.ACTIVE,
                                                                            Project.Status.ON_HOLD):
        actions.append("mark_reached")
    return actions


def allowed_actions(user, project: Project, cache: dict | None = None) -> list[str]:
    """Same rules as the services, so a button can never contradict a refusal."""
    cache = {} if cache is None else cache
    if not is_enabled("projects", project.entity_id):
        return []

    def perm(p: str) -> bool:
        key = (p, project.entity_id, project.carrying_unit_id)
        if key not in cache:
            cache[key] = has_perm(user, p, entity_id=project.entity_id, unit_id=project.carrying_unit_id)
        return cache[key]

    change, close, budget, open_ = perm(perms.CHANGE), perm(perms.CLOSE), perm(perms.CHANGE_BUDGET), project.is_open
    rules = {
        "change": open_ and change,
        "add_member": open_ and change,
        "add_milestone": open_ and change,
        "change_budget": open_ and budget,
        "record_expense": open_ and budget,
        "activate": project.status == Project.Status.DRAFT and change,
        "hold": project.status == Project.Status.ACTIVE and change,
        "resume": project.status == Project.Status.ON_HOLD and change,
        "close": project.status == Project.Status.ACTIVE and close and open_task_count(project) == 0,
        "cancel": project.status in (Project.Status.DRAFT, Project.Status.ACTIVE, Project.Status.ON_HOLD) and close,
    }
    return [a for a, ok in rules.items() if ok]
