"""Thin views: validate input, call a service or selector, serialize. No business rules here."""
from __future__ import annotations

from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from omni.core.audit import history
from omni.core.permissions import accessible_entities, entity_members
from omni.core.serializers import HistorySerializer

from .. import selectors
from ..models import Task
from ..services import task as svc
from .serializers import (
    AssignSerializer,
    CancelSerializer,
    MemberSerializer,
    TaskCreateSerializer,
    TaskDetailSerializer,
    TaskSerializer,
    TaskUpdateSerializer,
)

LIST_PARAMS = [OpenApiParameter(p, str, description=d) for p, d in [
    ("entity", "Entity id"), ("scope", "mine | unit | all (default)"), ("state", "open (default) | closed | all"),
    ("status", "Comma-separated statuses"), ("q", "Search in title and origin"), ("parent_id", "Subtasks of"),
    ("top", "true = top-level tasks only"), ("overdue", "true"), ("source_type", "e.g. correspondence.mail"),
    ("source_id", "Object id"), ("ordering", "due_on, created_at, priority, title"),
]]


def _with_counts(qs):
    return qs.annotate(subtasks_total=Count("subtasks", distinct=True),
                       subtasks_open=Count("subtasks", filter=Q(subtasks__status__in=Task.OPEN), distinct=True))


class TaskViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Tasks (module 12). One POST action per transition of docs/05-etats.md; no delete."""
    serializer_class = TaskSerializer

    def get_queryset(self):
        qs = _with_counts(selectors.visible_tasks(self.request.user))
        if self.action == "list":
            return selectors.filter_tasks(qs, self.request.query_params, self.request.user)
        return qs

    def _detail(self, task, code=status.HTTP_200_OK) -> Response:
        task = self.get_queryset().filter(pk=task.pk).first() or task
        return Response(TaskDetailSerializer(task, context=self.get_serializer_context()).data, status=code)

    def _input(self, serializer_class):
        s = serializer_class(data=self.request.data)
        s.is_valid(raise_exception=True)
        return s.validated_data

    @extend_schema(parameters=LIST_PARAMS)
    def list(self, request, *args, **kwargs):
        """A09 — My tasks, my unit, all; the board reads the same list."""
        return super().list(request, *args, **kwargs)

    @extend_schema(responses=TaskDetailSerializer)
    def retrieve(self, request, *args, **kwargs):
        """A10 — Task with the actions the user can do now."""
        return self._detail(self.get_object())

    @extend_schema(request=TaskCreateSerializer, responses={201: TaskDetailSerializer})
    def create(self, request):
        """A01 — Create; A02 — with `parent_id`, a subtask."""
        data = self._input(TaskCreateSerializer)
        parent_id = data.pop("parent_id")
        parent = get_object_or_404(selectors.visible_tasks(request.user), pk=parent_id) if parent_id else None
        return self._detail(svc.create_task(actor=request.user, parent=parent, **data), status.HTTP_201_CREATED)

    @extend_schema(request=TaskUpdateSerializer, responses=TaskDetailSerializer)
    def partial_update(self, request, pk=None):
        """A04 — Edit. Status, assignee and origin are refused here (422)."""
        task = self.get_object()
        s = TaskUpdateSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        extra = set(request.data) - set(TaskUpdateSerializer().fields)
        changes = {**s.validated_data, **{k: request.data[k] for k in extra}}
        return self._detail(svc.update_task(task=task, actor=request.user, changes=changes))

    @extend_schema(request=AssignSerializer, responses=TaskDetailSerializer)
    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        """A03 — Assign to a person and/or a unit."""
        data = self._input(AssignSerializer)
        kwargs = {"unit_id": data["unit_id"]} if "unit_id" in data else {}
        return self._detail(svc.assign_task(task=self.get_object(), actor=request.user,
                                            assignee_id=data["assignee_id"], **kwargs))

    @extend_schema(request=None, responses=TaskDetailSerializer)
    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        """A05 — Take in charge."""
        return self._detail(svc.start_task(task=self.get_object(), actor=request.user))

    @extend_schema(request=None, responses=TaskDetailSerializer)
    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        """A06 — Complete."""
        return self._detail(svc.complete_task(task=self.get_object(), actor=request.user))

    @extend_schema(request=CancelSerializer, responses=TaskDetailSerializer)
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """A07 — Cancel with a reason."""
        data = self._input(CancelSerializer)
        return self._detail(svc.cancel_task(task=self.get_object(), actor=request.user, reason=data["reason"]))

    @extend_schema(request=None, responses=TaskDetailSerializer)
    @action(detail=True, methods=["post"])
    def reopen(self, request, pk=None):
        """A08 — Reopen."""
        return self._detail(svc.reopen_task(task=self.get_object(), actor=request.user))

    @extend_schema(responses=HistorySerializer(many=True))
    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        """A10 — Journal of the task (module 6)."""
        task = get_object_or_404(selectors.visible_tasks(request.user), pk=pk)
        return Response(HistorySerializer(history(task), many=True).data)

    @extend_schema(parameters=[OpenApiParameter("entity", int)], responses=MemberSerializer(many=True))
    @action(detail=False, methods=["get"])
    def assignees(self, request):
        """People who can receive a task in the entity (holders of a position there)."""
        entity = request.query_params.get("entity")
        if not entity or not accessible_entities(request.user).filter(pk=entity).exists():
            return Response([])
        return Response(MemberSerializer(entity_members(int(entity)), many=True).data)
