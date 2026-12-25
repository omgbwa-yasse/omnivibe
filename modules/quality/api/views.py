"""Thin views: validate input, call a service or selector, serialize."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from omni.core.audit import history
from omni.core.permissions import accessible_entities, ensure_perm, has_perm
from omni.core.serializers import HistorySerializer

from .. import permissions as perms
from .. import selectors
from ..models import Action, ManagementReview, NcCategory, NonConformity, Process, QualityObjective
from ..services import actions as act_svc
from ..services import nonconformities as nc_svc
from ..services import processes as proc_svc
from ..services import reviews as rev_svc
from . import serializers as s


def _data(cls, request, partial: bool = False) -> dict:
    ser = cls(data=request.data, partial=partial)
    ser.is_valid(raise_exception=True)
    return dict(ser.validated_data)


def _entity(request) -> int:
    raw = request.query_params.get("entity")
    if not raw or not accessible_entities(request.user).filter(pk=raw).exists():
        raise ValidationError({"entity": ["Choose an entity you have access to."]})
    return int(raw)


def _text(request, key: str) -> str:
    return str(request.data.get(key, "") or "")


class ReferenceView(APIView):
    """GET /quality/references?entity= — categories, processes (for the forms)."""

    def get(self, request):
        entity_id = _entity(request)
        cats = NcCategory.objects.filter(entity_id=entity_id)
        procs = Process.objects.filter(entity_id=entity_id, is_active=True)
        return Response({
            "categories": [{"id": c.id, "code": c.code, "label": c.label(), "default_severity": c.default_severity,
                            "is_active": c.is_active} for c in cats],
            "processes": [{"id": str(p.id), "code": p.code, "label": str(p)} for p in procs]})


class NonConformityViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    def get_serializer_class(self):
        return s.NonConformitySerializer

    def get_queryset(self):
        qs = selectors.visible_ncs(self.request.user)
        if self.action != "list":
            return qs
        p = self.request.query_params
        if entity := p.get("entity"):
            qs = qs.filter(entity_id=entity)
        state = p.get("state", "open")
        if state == "open":
            qs = qs.filter(status__in=NonConformity.OPEN)
        elif state == "done":
            qs = qs.exclude(status__in=NonConformity.OPEN)
        for f in ("status", "severity", "source"):
            if v := p.get(f):
                qs = qs.filter(**{f"{f}__in": v.split(",")})
        if p.get("scope") == "mine":
            qs = qs.filter(owner_id=self.request.user.pk)
        elif p.get("scope") == "declared":
            qs = qs.filter(reporter_id=self.request.user.pk)
        if q := (p.get("q") or "").strip():
            qs = qs.filter(number__icontains=q) | qs.filter(title__icontains=q)
        return qs.order_by("-created_at")

    def _detail(self, nc, code=status.HTTP_200_OK):
        nc = NonConformity.objects.select_related("category", "process", "reporter", "owner").get(pk=nc.pk)
        return Response(s.NonConformityDetailSerializer(nc, context={"request": self.request}).data, status=code)

    def retrieve(self, request, pk=None):
        return self._detail(self.get_object())

    def create(self, request):
        d = _data(s.NcCreateSerializer, request)
        nc = nc_svc.create_nonconformity(actor=request.user, **d)
        return self._detail(nc, status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        d = _data(s.NcAnalysisSerializer, request, partial=True)
        return self._detail(nc_svc.update_analysis(actor=request.user, nc=self.get_object(), changes=d))

    @action(detail=True, methods=["post"], url_path="start-analysis")
    def start_analysis(self, request, pk=None):
        return self._detail(nc_svc.start_analysis(actor=request.user, nc=self.get_object()))

    @action(detail=True, methods=["post"], url_path="close-minor")
    def close_minor(self, request, pk=None):
        return self._detail(nc_svc.close_minor(actor=request.user, nc=self.get_object()))

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return self._detail(nc_svc.cancel_nonconformity(actor=request.user, nc=self.get_object(),
                                                        reason=_text(request, "reason")))

    @action(detail=True, methods=["post"])
    def actions(self, request, pk=None):
        nc = self.get_object()
        d = _data(s.ActionCreateSerializer, request)
        d.pop("entity_id", None)
        d.pop("nonconformity_id", None)
        act_svc.create_action(actor=request.user, entity_id=nc.entity_id, nonconformity=nc, **d)
        return self._detail(nc, status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        nc = self.get_object()
        return Response(HistorySerializer(history(nc), many=True).data)


class ActionViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = s.ActionSerializer

    def get_queryset(self):
        qs = selectors.visible_actions(self.request.user)
        if self.action != "list":
            return qs
        p = self.request.query_params
        if entity := p.get("entity"):
            qs = qs.filter(entity_id=entity)
        scope = p.get("scope", "")
        if scope == "mine":
            qs = qs.filter(owner_id=self.request.user.pk)
        elif scope == "to_verify":
            qs = qs.filter(status=Action.Status.DONE).exclude(owner_id=self.request.user.pk)
        state = p.get("state", "open")
        if state == "open":
            qs = qs.filter(status__in=[*Action.OPEN, Action.Status.DONE])
        elif state == "done":
            qs = qs.filter(status__in=[Action.Status.VERIFIED, Action.Status.CANCELLED])
        if p.get("overdue") == "true":
            qs = qs.filter(status__in=Action.OPEN, due_on__lt=timezone.localdate())
        return qs

    def _out(self, a, code=status.HTTP_200_OK):
        return Response(self.get_serializer(a).data, status=code)

    def create(self, request):
        """Preventive or improvement action without non-conformity (quality.manage)."""
        d = _data(s.ActionCreateSerializer, request)
        entity_id = d.pop("entity_id", None)
        if not entity_id:
            raise ValidationError({"entity_id": ["This field is required."]})
        nc_id = d.pop("nonconformity_id", None)
        nc = get_object_or_404(selectors.visible_ncs(request.user), pk=nc_id) if nc_id else None
        return self._out(act_svc.create_action(actor=request.user, entity_id=entity_id, nonconformity=nc, **d),
                         status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        return self._out(act_svc.start_action(actor=request.user, action=self.get_object()))

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        return self._out(act_svc.complete_action(actor=request.user, action=self.get_object(),
                                                 result=_text(request, "result")))

    @action(detail=True, methods=["post"])
    def verify(self, request, pk=None):
        eff = request.data.get("effective")
        if eff not in (True, False, "true", "false"):
            raise ValidationError({"effective": ["Say whether the action was effective."]})
        return self._out(act_svc.verify_action(actor=request.user, action=self.get_object(),
                                               effective=eff in (True, "true"), comment=_text(request, "comment")))

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return self._out(act_svc.cancel_action(actor=request.user, action=self.get_object(),
                                               reason=_text(request, "reason")))


class ProcessViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = s.ProcessSerializer

    def get_queryset(self):
        qs = selectors.visible_processes(self.request.user)
        if entity := self.request.query_params.get("entity"):
            qs = qs.filter(entity_id=entity)
        if self.request.query_params.get("all") != "true":
            qs = qs.filter(is_active=True)
        return qs.prefetch_related("objectives__measurements")

    def create(self, request):
        d = _data(s.ProcessWriteSerializer, request)
        for f in ("entity_id", "code", "name"):
            if f not in d:
                raise ValidationError({f: ["This field is required."]})
        p = proc_svc.create_process(actor=request.user, entity_id=d.pop("entity_id"), code=d.pop("code"),
                                    name=d.pop("name"), **d)
        return Response(self.get_serializer(p).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        d = _data(s.ProcessWriteSerializer, request, partial=True)
        return Response(self.get_serializer(proc_svc.update_process(actor=request.user, process=self.get_object(),
                                                                    changes=d)).data)

    @action(detail=True, methods=["post"])
    def objectives(self, request, pk=None):
        d = request.data
        o = proc_svc.create_objective(actor=request.user, process=self.get_object(), title=_text(request, "title"),
                                      target=d.get("target"), direction=str(d.get("direction") or "up"),
                                      frequency=str(d.get("frequency") or "monthly"),
                                      unit_label=_text(request, "unit_label"),
                                      due_on=dt.date.fromisoformat(d["due_on"]) if d.get("due_on") else None)
        return Response(s.ObjectiveSerializer(o).data, status=status.HTTP_201_CREATED)


class ObjectiveViewSet(viewsets.GenericViewSet):
    def get_queryset(self):
        return QualityObjective.objects.filter(process__in=selectors.visible_processes(self.request.user))

    @action(detail=True, methods=["post"])
    def measurements(self, request, pk=None):
        o = self.get_object()
        try:
            period_end = dt.date.fromisoformat(str(request.data.get("period_end")))
        except ValueError:
            raise ValidationError({"period_end": ["Give a date."]}) from None
        if request.data.get("value") in (None, ""):
            raise ValidationError({"value": ["Give a value."]})
        proc_svc.record_measurement(actor=request.user, objective=o, period_end=period_end,
                                    value=request.data.get("value"), comment=_text(request, "comment"))
        return Response(s.ObjectiveSerializer(QualityObjective.objects.get(pk=o.pk)).data,
                        status=status.HTTP_201_CREATED)


class ReviewViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = s.ReviewSerializer

    def get_queryset(self):
        ids = [e for e in accessible_entities(self.request.user).values_list("pk", flat=True)
               if has_perm(self.request.user, perms.REVIEW, entity_id=e)
               or has_perm(self.request.user, perms.REPORT, entity_id=e)]
        qs = ManagementReview.objects.filter(entity_id__in=ids)
        if entity := self.request.query_params.get("entity"):
            qs = qs.filter(entity_id=entity)
        return qs

    def retrieve(self, request, pk=None):
        r = self.get_object()
        return Response({**self.get_serializer(r).data, "inputs": rev_svc.inputs_of(r),
                         "can_review": has_perm(request.user, perms.REVIEW, entity_id=r.entity_id)})

    def create(self, request):
        d = request.data
        try:
            dates = {k: dt.date.fromisoformat(str(d.get(k))) for k in ("held_on", "period_start", "period_end")}
        except ValueError:
            raise ValidationError({"held_on": ["Give the dates."]}) from None
        r = rev_svc.create_review(actor=request.user, entity_id=int(d.get("entity_id") or 0),
                                  title=_text(request, "title"), participants=_text(request, "participants"), **dates)
        return Response(self.get_serializer(r).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def hold(self, request, pk=None):
        r = rev_svc.hold_review(actor=request.user, review=self.get_object(),
                                conclusions=_text(request, "conclusions"),
                                participants=request.data.get("participants"))
        return Response(self.get_serializer(r).data)

    @action(detail=True, methods=["post"])
    def decisions(self, request, pk=None):
        d = request.data
        rev_svc.add_decision(actor=request.user, review=self.get_object(), text=_text(request, "text"),
                             owner_id=int(d["owner_id"]) if d.get("owner_id") else None,
                             due_on=dt.date.fromisoformat(d["due_on"]) if d.get("due_on") else None)
        return Response(self.get_serializer(self.get_object()).data, status=status.HTTP_201_CREATED)


class ReportView(APIView):
    """GET /quality/reports/{nonconformities|actions|objectives|complaints}?entity=&start=&end= (R01–R04)."""

    def get(self, request, code: str):
        entity_id = _entity(request)
        ensure_perm(request.user, perms.REPORT, entity_id=entity_id)
        today = timezone.localdate()
        try:
            start = dt.date.fromisoformat(request.query_params.get("start") or f"{today:%Y}-01-01")
            end = dt.date.fromisoformat(request.query_params.get("end") or today.isoformat())
        except ValueError:
            raise ValidationError({"start": ["Use YYYY-MM-DD."]}) from None
        reports = {"nonconformities": lambda: selectors.report_ncs(entity_id, start, end),
                   "actions": lambda: selectors.report_actions(entity_id, start, end),
                   "objectives": lambda: selectors.report_objectives(entity_id),
                   "complaints": lambda: selectors.report_complaints(entity_id, start, end)}
        if code not in reports:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(reports[code]())
