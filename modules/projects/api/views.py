"""Thin views: validate input, call a service or selector, serialize. No business rules here."""
from __future__ import annotations

from decimal import Decimal

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from omni.core.audit import history
from omni.core.permissions import PermissionDenied
from omni.core.serializers import HistorySerializer

from .. import permissions as perms
from .. import selectors
from ..models import Milestone, Project
from ..services import project as svc
from .serializers import (
    BudgetEntrySerializer,
    ExpenseSerializer,
    LinkTaskSerializer,
    MemberInputSerializer,
    MemberSerializer,
    MilestoneCreateSerializer,
    MilestoneMarkSerializer,
    MilestoneSerializer,
    MilestoneUpdateSerializer,
    ProjectCreateSerializer,
    ProjectDetailSerializer,
    ProjectSerializer,
    ProjectTaskCreateSerializer,
    ProjectTaskSerializer,
    ProjectUpdateSerializer,
    ReasonSerializer,
    ReorderSerializer,
    SetBudgetSerializer,
)

LIST_PARAMS = [OpenApiParameter(p, str, description=d) for p, d in [
    ("entity", "Entity id"), ("status", "Comma-separated statuses"), ("manager_id", "Project manager"),
    ("unit_id", "Carrying unit"), ("open", "true = draft, active or on hold"), ("q", "Code, name, description"),
    ("ordering", "created_at, start_date, end_date, code, name, status"),
]]


class ProjectViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Projects (module 13). One POST action per activity and transition; no delete."""
    serializer_class = ProjectSerializer

    def get_queryset(self):
        qs = selectors.with_totals(selectors.visible_projects(self.request.user)).prefetch_related("milestones")
        if self.action == "list":
            return selectors.filter_projects(qs, self.request.query_params, self.request.user)
        return qs

    def _detail(self, project: Project, code=status.HTTP_200_OK) -> Response:
        project = self.get_queryset().filter(pk=project.pk).first() or project
        return Response(ProjectDetailSerializer(project, context=self.get_serializer_context()).data, status=code)

    def _input(self, serializer_class):
        s = serializer_class(data=self.request.data)
        s.is_valid(raise_exception=True)
        return s.validated_data

    @extend_schema(parameters=LIST_PARAMS)
    def list(self, request, *args, **kwargs):
        """A08 — Projects visible to the user."""
        return super().list(request, *args, **kwargs)

    @extend_schema(responses=ProjectDetailSerializer)
    def retrieve(self, request, *args, **kwargs):
        """A08 — Dashboard figures and the actions the user can do now."""
        return self._detail(self.get_object())

    @extend_schema(request=ProjectCreateSerializer, responses={201: ProjectDetailSerializer})
    def create(self, request):
        """A01 — Create a draft project; the code is generated."""
        data = self._input(ProjectCreateSerializer)
        return self._detail(svc.create_project(actor=request.user, **data), status.HTTP_201_CREATED)

    @extend_schema(request=ProjectUpdateSerializer, responses=ProjectDetailSerializer)
    def partial_update(self, request, pk=None):
        """A02 — Edit name, description, dates, manager, carrying unit."""
        project = self.get_object()
        s = ProjectUpdateSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        extra = set(request.data) - set(ProjectUpdateSerializer().fields)
        changes = {**s.validated_data, **{k: request.data[k] for k in extra}}
        return self._detail(svc.update_project(project=project, actor=request.user, changes=changes))

    # ── A02 budget ───────────────────────────────────────────────────────────────────────
    @extend_schema(request=SetBudgetSerializer, responses=ProjectDetailSerializer)
    @action(detail=True, methods=["post"])
    def budget(self, request, pk=None):
        """A02 — Define the planned budget."""
        data = self._input(SetBudgetSerializer)
        return self._detail(svc.set_budget(project=self.get_object(), actor=request.user, **data))

    # ── A03 members ──────────────────────────────────────────────────────────────────────
    @extend_schema(parameters=[OpenApiParameter("project", str)], responses=MemberSerializer(many=True))
    @action(detail=True, methods=["get", "post"])
    def members(self, request, pk=None):
        """A03 — List or add the members of the project."""
        project = self.get_object()
        if request.method == "GET":
            return Response(MemberSerializer(project.members.select_related("user"), many=True).data)
        data = self._input(MemberInputSerializer)
        member = svc.add_member(project=project, actor=request.user, **data)
        return Response(MemberSerializer(member).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=None, responses={204: None})
    @action(detail=True, methods=["delete"], url_path=r"members/(?P<user_id>[0-9]+)")
    def remove_member(self, request, pk=None, user_id=None):
        """A03 — Remove a member (never the manager)."""
        svc.remove_member(project=self.get_object(), actor=request.user, user_id=int(user_id))
        return Response(status=status.HTTP_204_NO_CONTENT)

    # ── A05 / A07 milestones ─────────────────────────────────────────────────────────────
    @extend_schema(request=MilestoneCreateSerializer, responses=MilestoneSerializer(many=True))
    @action(detail=True, methods=["get", "post"])
    def milestones(self, request, pk=None):
        """A05 — List or create milestones."""
        project = self.get_object()
        if request.method == "GET":
            return Response(MilestoneSerializer(project.milestones.all(), many=True,
                                                context=self.get_serializer_context()).data)
        data = self._input(MilestoneCreateSerializer)
        milestone = svc.create_milestone(project=project, actor=request.user, **data)
        return Response(MilestoneSerializer(milestone, context=self.get_serializer_context()).data,
                        status=status.HTTP_201_CREATED)

    @extend_schema(request=ReorderSerializer, responses=MilestoneSerializer(many=True))
    @action(detail=True, methods=["post"], url_path="milestones/reorder")
    def reorder_milestones(self, request, pk=None):
        """A07 — Give a contiguous order to every milestone."""
        data = self._input(ReorderSerializer)
        milestones = svc.reorder_milestones(project=self.get_object(), actor=request.user,
                                            milestone_ids=data["milestone_ids"])
        return Response(MilestoneSerializer(milestones, many=True, context=self.get_serializer_context()).data)

    # ── A06 tasks ────────────────────────────────────────────────────────────────────────
    @extend_schema(request=ProjectTaskCreateSerializer, responses=ProjectTaskSerializer(many=True))
    @action(detail=True, methods=["get", "post"])
    def tasks(self, request, pk=None):
        """A06 — List, link (task_id) or create a task of module 12."""
        project = self.get_object()
        if request.method == "GET":
            links = project.task_links.select_related("task", "task__assignee", "milestone")
            return Response(ProjectTaskSerializer(links, many=True).data)
        data = self._input(ProjectTaskCreateSerializer)
        link = svc.create_task(project=project, actor=request.user, **data)
        return Response(ProjectTaskSerializer(link).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=LinkTaskSerializer, responses={201: ProjectTaskSerializer})
    @action(detail=True, methods=["post"], url_path="tasks/link")
    def link_task(self, request, pk=None):
        """A06 — Link an existing task of the same entity."""
        data = self._input(LinkTaskSerializer)
        link = svc.link_task(project=self.get_object(), actor=request.user, **data)
        return Response(ProjectTaskSerializer(link).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=None, responses={204: None})
    @action(detail=True, methods=["delete"], url_path=r"tasks/(?P<link_id>[0-9]+)")
    def unlink_task(self, request, pk=None, link_id=None):
        """A06 — Remove a task link; the task itself stays."""
        project = self.get_object()
        link = get_object_or_404(project.task_links.select_related("task"), pk=link_id)
        svc.unlink_task(link=link, actor=request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)

    # ── A09 / A10 budget entries ─────────────────────────────────────────────────────────
    @extend_schema(request=ExpenseSerializer, responses=BudgetEntrySerializer(many=True))
    @action(detail=True, methods=["get", "post"])
    def expenses(self, request, pk=None):
        """A09 — List or record real expenses (right `view_budget` / `change_budget`)."""
        project = self.get_object()
        if request.method == "GET":
            if not selectors.can_view_budget(request.user, project):
                raise PermissionDenied(perms.VIEW_BUDGET)
            return Response(BudgetEntrySerializer(project.budget_entries.select_related("entered_by"), many=True).data)
        data = self._input(ExpenseSerializer)
        entry = svc.record_expense(project=project, actor=request.user, **data)
        return Response(BudgetEntrySerializer(entry).data, status=status.HTTP_201_CREATED)

    # ── Transitions ──────────────────────────────────────────────────────────────────────
    @extend_schema(request=None, responses=ProjectDetailSerializer)
    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        """A04 — Draft → active."""
        return self._detail(svc.activate_project(project=self.get_object(), actor=request.user))

    @extend_schema(request=ReasonSerializer, responses=ProjectDetailSerializer)
    @action(detail=True, methods=["post"])
    def hold(self, request, pk=None):
        """A11 — Active → on hold (reason required)."""
        data = self._input(ReasonSerializer)
        return self._detail(svc.hold_project(project=self.get_object(), actor=request.user, reason=data["reason"]))

    @extend_schema(request=None, responses=ProjectDetailSerializer)
    @action(detail=True, methods=["post"])
    def resume(self, request, pk=None):
        """A12 — On hold → active."""
        return self._detail(svc.resume_project(project=self.get_object(), actor=request.user))

    @extend_schema(request=None, responses=ProjectDetailSerializer)
    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        """A13 — Active → closed (no open task)."""
        return self._detail(svc.close_project(project=self.get_object(), actor=request.user))

    @extend_schema(request=ReasonSerializer, responses=ProjectDetailSerializer)
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """A14 — Cancel the project and its open tasks (reason required)."""
        data = self._input(ReasonSerializer)
        return self._detail(svc.cancel_project(project=self.get_object(), actor=request.user, reason=data["reason"]))

    # ── Dashboard and history ────────────────────────────────────────────────────────────
    @extend_schema(responses={200: dict})
    @action(detail=True, methods=["get"])
    def dashboard(self, request, pk=None):
        """A08 — Progress, milestones and budget in one payload."""
        project = self.get_object()
        budget = selectors.can_view_budget(request.user, project)
        spent = selectors.spent_amount(project)
        return Response({
            "project": ProjectDetailSerializer(project, context=self.get_serializer_context()).data,
            "milestones": MilestoneSerializer(project.milestones.all(), many=True,
                                              context=self.get_serializer_context()).data,
            "tasks_open": selectors.open_task_count(project),
            "spent": str(spent.quantize(Decimal("0.01"))) if budget else None,
            "remaining": str((project.budget_amount - spent).quantize(Decimal("0.01"))) if budget else None,
            "overrun": selectors.budget_overrun(project) if budget else None,
            "recent_expenses": BudgetEntrySerializer(project.budget_entries.select_related("entered_by")[:10],
                                                     many=True).data if budget else None,
        })

    @extend_schema(responses=HistorySerializer(many=True))
    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        """Journal of the project (module 6)."""
        project = get_object_or_404(selectors.visible_projects(request.user), pk=pk)
        return Response(HistorySerializer(history(project), many=True).data)


class MilestoneViewSet(mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Milestones: correct, mark reached or missed (A05, A06)."""
    serializer_class = MilestoneSerializer

    def get_queryset(self):
        projects = selectors.visible_projects(self.request.user)
        return Milestone.objects.filter(project__in=projects).select_related("project")

    @extend_schema(request=MilestoneUpdateSerializer, responses=MilestoneSerializer)
    def partial_update(self, request, pk=None):
        """A05 — Correct a milestone of an open project."""
        milestone = self.get_object()
        s = MilestoneUpdateSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        extra = set(request.data) - set(MilestoneUpdateSerializer().fields)
        changes = {**s.validated_data, **{k: request.data[k] for k in extra}}
        return Response(MilestoneSerializer(svc.update_milestone(milestone=milestone, actor=request.user,
                                                                 changes=changes),
                                            context=self.get_serializer_context()).data)

    @extend_schema(request=MilestoneMarkSerializer, responses=MilestoneSerializer)
    @action(detail=True, methods=["post"])
    def mark(self, request, pk=None):
        """A06 — Mark reached or missed."""
        data = self._input(MilestoneMarkSerializer)
        milestone = svc.mark_milestone(milestone=self.get_object(), actor=request.user, status=data["status"])
        return Response(MilestoneSerializer(milestone, context=self.get_serializer_context()).data)

    def _input(self, serializer_class):
        s = serializer_class(data=self.request.data)
        s.is_valid(raise_exception=True)
        return s.validated_data
