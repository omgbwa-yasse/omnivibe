"""Serializers: input validation and output shape. Budget fields disappear without `view_budget`."""
from __future__ import annotations

from decimal import Decimal
from typing import Any, cast

from rest_framework import serializers

from ..models import BudgetEntry, Milestone, Project, ProjectMember, ProjectTask
from ..selectors import (
    allowed_actions,
    budget_overrun,
    can_view_budget,
    milestone_actions,
    milestone_is_late,
    progress,
    spent_amount,
)


def _name(user) -> str | None:
    return (user.get_full_name() or user.get_username()) if user else None


class ProjectSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    manager_id = serializers.IntegerField(read_only=True)
    manager_name = serializers.SerializerMethodField()
    carrying_unit_id = serializers.IntegerField(read_only=True, allow_null=True)
    carrying_unit_name = serializers.CharField(source="carrying_unit.name", read_only=True, default=None)
    budget_amount = serializers.SerializerMethodField()
    spent = serializers.SerializerMethodField()
    remaining = serializers.SerializerMethodField()
    overrun = serializers.SerializerMethodField()
    progress = serializers.SerializerMethodField()
    task_total = serializers.IntegerField(read_only=True, default=0)
    task_done = serializers.IntegerField(read_only=True, default=0)
    tasks_open = serializers.IntegerField(read_only=True, default=0)
    milestones_total = serializers.IntegerField(read_only=True, default=0)
    milestones_reached = serializers.IntegerField(read_only=True, default=0)
    created_by_name = serializers.SerializerMethodField()
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = ["id", "entity_id", "code", "name", "description", "status", "start_date", "end_date",
                  "budget_amount", "currency", "spent", "remaining", "overrun", "manager_id", "manager_name",
                  "carrying_unit_id", "carrying_unit_name", "progress", "task_total", "task_done", "tasks_open",
                  "milestones_total", "milestones_reached", "hold_reason", "closed_at", "cancel_reason",
                  "cancelled_at", "created_by_name", "created_at", "updated_at", "allowed_actions"]
        read_only_fields = fields

    def _budget(self, project: Project) -> bool:
        user = self.context["request"].user
        cache = cast(dict[str, Any], self.context).setdefault("_budget_cache", {})
        key = project.pk
        if key not in cache:
            cache[key] = can_view_budget(user, project)
        return bool(cache[key])

    def get_budget_amount(self, project: Project):
        return str(project.budget_amount) if self._budget(project) else None

    def get_spent(self, project: Project):
        return str(spent_amount(project).quantize(Decimal("0.01"))) if self._budget(project) else None

    def get_remaining(self, project: Project):
        return (str((project.budget_amount - spent_amount(project)).quantize(Decimal("0.01")))
                if self._budget(project) else None)

    def get_overrun(self, project: Project) -> bool | None:
        return budget_overrun(project) if self._budget(project) else None

    def get_progress(self, project: Project) -> int:
        return progress(project)

    def get_manager_name(self, project: Project) -> str | None:
        return _name(project.manager)

    def get_created_by_name(self, project: Project) -> str | None:
        return _name(project.created_by)

    def get_allowed_actions(self, project: Project) -> list[str]:
        cache = cast(dict[str, Any], self.context).setdefault("_actions_cache", {})
        return allowed_actions(self.context["request"].user, project, cache)


ProjectDetailSerializer = ProjectSerializer


class MilestoneSerializer(serializers.ModelSerializer):
    project_id = serializers.UUIDField(read_only=True)
    late = serializers.SerializerMethodField()
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = Milestone
        fields = ["id", "project_id", "name", "due_date", "status", "order", "reached_at", "late",
                  "allowed_actions"]
        read_only_fields = fields

    def get_late(self, milestone: Milestone) -> bool:
        return milestone_is_late(milestone)

    def get_allowed_actions(self, milestone: Milestone) -> list[str]:
        return milestone_actions(self.context["request"].user, milestone)


class MemberSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(read_only=True)
    name = serializers.SerializerMethodField()

    class Meta:
        model = ProjectMember
        fields = ["user_id", "name", "role", "joined_at"]
        read_only_fields = fields

    def get_name(self, member: ProjectMember) -> str | None:
        return _name(member.user)


class BudgetEntrySerializer(serializers.ModelSerializer):
    entered_by_name = serializers.SerializerMethodField()

    class Meta:
        model = BudgetEntry
        fields = ["id", "incurred_on", "label", "amount", "category", "entered_by_name", "created_at"]
        read_only_fields = fields

    def get_entered_by_name(self, entry: BudgetEntry) -> str | None:
        return _name(entry.entered_by)


class ProjectTaskSerializer(serializers.ModelSerializer):
    task_id = serializers.UUIDField(read_only=True)
    task_title = serializers.CharField(source="task.title", read_only=True)
    task_status = serializers.CharField(source="task.status", read_only=True)
    task_due_on = serializers.DateField(source="task.due_on", read_only=True, allow_null=True, default=None)
    task_assignee_name = serializers.SerializerMethodField()
    milestone_id = serializers.UUIDField(read_only=True, allow_null=True)
    milestone_name = serializers.CharField(source="milestone.name", read_only=True, default=None)

    class Meta:
        model = ProjectTask
        fields = ["id", "task_id", "task_title", "task_status", "task_due_on", "task_assignee_name",
                  "milestone_id", "milestone_name", "linked_at"]
        read_only_fields = fields

    def get_task_assignee_name(self, link: ProjectTask) -> str | None:
        return _name(link.task.assignee)


# ── Inputs ───────────────────────────────────────────────────────────────────────────────
class ProjectCreateSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField()
    name = serializers.CharField(max_length=200, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    manager_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    carrying_unit_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    budget_amount = serializers.DecimalField(max_digits=14, decimal_places=2, required=False, default=Decimal("0"))
    currency = serializers.CharField(max_length=3, required=False, allow_blank=True, default=None)


class ProjectUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200, required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)
    manager_id = serializers.IntegerField(required=False)
    carrying_unit_id = serializers.IntegerField(required=False, allow_null=True)


class SetBudgetSerializer(serializers.Serializer):
    budget_amount = serializers.DecimalField(max_digits=14, decimal_places=2)
    currency = serializers.CharField(max_length=3, required=False, allow_blank=True)


class ReasonSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, allow_blank=True)


class MemberInputSerializer(serializers.Serializer):
    user_id = serializers.IntegerField()
    role = serializers.ChoiceField(choices=ProjectMember.Role.choices, default=ProjectMember.Role.MEMBER)


class MilestoneCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200, allow_blank=True)
    due_date = serializers.DateField()
    order = serializers.IntegerField(required=False, allow_null=True, min_value=1, default=None)


class MilestoneUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200, required=False, allow_blank=True)
    due_date = serializers.DateField(required=False)
    order = serializers.IntegerField(required=False, min_value=1)


class MilestoneMarkSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[Milestone.Status.REACHED, Milestone.Status.MISSED])


class ReorderSerializer(serializers.Serializer):
    milestone_ids = serializers.ListField(child=serializers.UUIDField(), allow_empty=False)


class LinkTaskSerializer(serializers.Serializer):
    task_id = serializers.UUIDField()
    milestone_id = serializers.UUIDField(required=False, allow_null=True, default=None)


class ProjectTaskCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    due_on = serializers.DateField(required=False, allow_null=True, default=None)
    assignee_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    unit_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    priority = serializers.ChoiceField(choices=["low", "normal", "high"], default="normal")
    milestone_id = serializers.UUIDField(required=False, allow_null=True, default=None)


class ExpenseSerializer(serializers.Serializer):
    incurred_on = serializers.DateField(required=False, allow_null=True, default=None)
    label = serializers.CharField(max_length=200, allow_blank=True)  # type: ignore[assignment]
    amount = serializers.DecimalField(max_digits=14, decimal_places=2)
    category = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")
