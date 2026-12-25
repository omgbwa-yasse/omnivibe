"""Serializers: shape only, no business rules (those live in services)."""
from __future__ import annotations

from typing import Any, cast

from rest_framework import serializers

from ..models import Task
from ..selectors import allowed_actions


def _name(user) -> str | None:
    return (user.get_full_name() or user.get_username()) if user else None


class TaskSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    assignee_id = serializers.IntegerField(read_only=True, allow_null=True)
    assignee_name = serializers.SerializerMethodField()
    unit_id = serializers.IntegerField(read_only=True, allow_null=True)
    unit_name = serializers.CharField(source="unit.name", read_only=True, allow_null=True, default=None)
    parent_id = serializers.UUIDField(read_only=True, allow_null=True)
    parent_title = serializers.CharField(source="parent.title", read_only=True, allow_null=True, default=None)
    created_by_name = serializers.SerializerMethodField()
    overdue = serializers.BooleanField(read_only=True)
    subtasks_open = serializers.IntegerField(read_only=True, default=0)
    subtasks_total = serializers.IntegerField(read_only=True, default=0)
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = ["id", "entity_id", "title", "description", "status", "priority", "due_on", "assignee_id",
                  "assignee_name", "unit_id", "unit_name", "parent_id", "parent_title", "source_type", "source_id",
                  "source_label", "cancel_reason", "completed_at", "overdue", "subtasks_open", "subtasks_total",
                  "created_by_name", "created_at", "updated_at", "allowed_actions"]
        read_only_fields = fields

    def get_allowed_actions(self, task: Task) -> list[str]:
        """Same rules as the services, cached per request: the board shows only possible buttons."""
        cache = cast(dict[str, Any], self.context).setdefault("_actions_cache", {})
        return allowed_actions(self.context["request"].user, task, cache)

    def get_assignee_name(self, task: Task) -> str | None:
        return _name(task.assignee)

    def get_created_by_name(self, task: Task) -> str | None:
        return _name(task.created_by)


TaskDetailSerializer = TaskSerializer  # the list already carries allowed_actions


class TaskCreateSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField()
    title = serializers.CharField(max_length=200, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    priority = serializers.ChoiceField(choices=Task.Priority.choices, default=Task.Priority.NORMAL)
    due_on = serializers.DateField(required=False, allow_null=True, default=None)
    assignee_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    unit_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    parent_id = serializers.UUIDField(required=False, allow_null=True, default=None)


class TaskUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200, required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    priority = serializers.ChoiceField(choices=Task.Priority.choices, required=False)
    due_on = serializers.DateField(required=False, allow_null=True)


class AssignSerializer(serializers.Serializer):
    assignee_id = serializers.IntegerField(allow_null=True)
    unit_id = serializers.IntegerField(required=False, allow_null=True)


class CancelSerializer(serializers.Serializer):
    reason = serializers.CharField(allow_blank=True)


class MemberSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.SerializerMethodField()

    def get_name(self, user) -> str:
        return user.get_full_name() or user.get_username()
