"""Thin views: validate input, call a service or selector, serialize."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from omni.core.audit import history
from omni.core.permissions import accessible_entities, ensure_perm, filter_queryset, has_perm
from omni.core.serializers import HistorySerializer

from .. import permissions as perms
from .. import selectors
from ..models import FailureReason, Intervention, ServiceSite, ServiceType
from ..services import interventions as svc
from ..services import resources as res
from . import serializers as s


def _data(cls, request) -> dict:
    ser = cls(data=request.data)
    ser.is_valid(raise_exception=True)
    return dict(ser.validated_data)


def _entity(request) -> int:
    raw = request.query_params.get("entity")
    if not raw or not accessible_entities(request.user).filter(pk=raw).exists():
        raise ValidationError({"entity": ["Choose an entity you have access to."]})
    return int(raw)


def _day(request) -> dt.date:
    raw = request.query_params.get("day")
    try:
        return dt.date.fromisoformat(raw) if raw else timezone.localdate()
    except ValueError:
        raise ValidationError({"day": ["Use YYYY-MM-DD."]}) from None


def _type_row(t: ServiceType) -> dict:
    return {"id": t.id, "code": t.code, "label": t.label(), "labels": t.labels, "prefix": t.prefix, "kind": t.kind,
            "duration_minutes": t.duration_minutes, "skill": t.skill, "requires_signature": t.requires_signature,
            "checklist": t.checklist, "is_active": t.is_active,
            "hourly_rate": t.hourly_rate}


class ReferenceView(APIView):
    """GET /field/references?entity= — types, failure reasons, technicians, and the caller's rights."""

    def get(self, request):
        e = _entity(request)
        u = request.user
        return Response({
            "types": [_type_row(t) for t in ServiceType.objects.filter(entity_id=e)],
            "reasons": [{"id": r.id, "code": r.code, "label": r.label()}
                        for r in FailureReason.objects.filter(entity_id=e, is_active=True)],
            "technicians": s.TechnicianSerializer(selectors.technicians(e, active=False), many=True).data,
            "rights": {p.split(".")[1]: has_perm(u, p, entity_id=e) or bool(
                filter_queryset(Intervention.objects.filter(entity_id=e), u, p, unit_field="unit_id").exists()
                if p in (perms.VIEW, perms.DISPATCH) else False) for p in perms.ALL},
        })


class InterventionViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = s.InterventionSerializer

    def get_queryset(self):
        qs = selectors.visible_interventions(self.request.user)
        if self.action != "list":
            return qs
        p = self.request.query_params
        if entity := p.get("entity"):
            qs = qs.filter(entity_id=entity)
        state = p.get("state", "open")
        if state == "open":
            qs = qs.filter(status__in=Intervention.OPEN)
        elif state == "done":
            qs = qs.exclude(status__in=Intervention.OPEN)
        for f in ("status", "priority"):
            if v := p.get(f):
                qs = qs.filter(**{f"{f}__in": v.split(",")})
        if v := p.get("technician"):
            qs = qs.filter(technician_id=v)
        if v := p.get("customer"):
            qs = qs.filter(customer_id=v)
        if p.get("scope") == "mine":
            qs = qs.filter(technician_id=self.request.user.pk)
        elif p.get("scope") == "requested":
            qs = qs.filter(requester_id=self.request.user.pk)
        if q := p.get("q"):
            qs = qs.filter(Q(number__icontains=q) | Q(title__icontains=q) | Q(customer__name__icontains=q))
        return qs.order_by("-created_at")

    def _detail(self, i, code=status.HTTP_200_OK):
        i = Intervention.objects.select_related("customer", "site", "type", "technician", "requester").get(pk=i.pk)
        return Response(s.InterventionDetailSerializer(i, context={"request": self.request}).data, status=code)

    def retrieve(self, request, pk=None):
        return self._detail(self.get_object())

    def create(self, request):
        d = _data(s.RequestSerializer, request)
        return self._detail(svc.request_intervention(actor=request.user, **d), status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def schedule(self, request, pk=None):
        d = _data(s.ScheduleSerializer, request)
        return self._detail(svc.schedule_intervention(actor=request.user, intervention=self.get_object(), **d))

    @action(detail=True, methods=["post"], url_path="start-travel")
    def start_travel(self, request, pk=None):
        return self._detail(svc.start_travel(actor=request.user, intervention=self.get_object(),
                                             occurred_at=request.data.get("occurred_at")))

    @action(detail=True, methods=["post"])
    def arrive(self, request, pk=None):
        return self._detail(svc.arrive(actor=request.user, intervention=self.get_object(),
                                       latitude=request.data.get("latitude"),
                                       longitude=request.data.get("longitude"),
                                       occurred_at=request.data.get("occurred_at")))

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        d = _data(s.CompleteSerializer, request)
        return self._detail(svc.complete_intervention(actor=request.user, intervention=self.get_object(), **d))

    @action(detail=True, methods=["post"], url_path="fail-visit")
    def fail_visit(self, request, pk=None):
        return self._detail(svc.fail_visit(actor=request.user, intervention=self.get_object(),
                                           reason_id=request.data.get("reason_id"),
                                           comment=str(request.data.get("comment", "") or "")))

    @action(detail=True, methods=["post"])
    def validate(self, request, pk=None):
        billable = request.data.get("billable", True)
        return self._detail(svc.validate_intervention(actor=request.user, intervention=self.get_object(),
                                                      billable=billable not in (False, "false", "0", 0)))

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return self._detail(svc.cancel_intervention(actor=request.user, intervention=self.get_object(),
                                                    reason=str(request.data.get("reason", "") or "")))

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        return Response(HistorySerializer(history(self.get_object()), many=True).data)


def _slot(i: Intervention) -> dict:
    return {"id": str(i.id), "number": i.number, "title": i.title, "status": i.status, "priority": i.priority,
            "customer_name": i.customer.name, "site_name": i.site.name, "city": i.site.city,
            "type_label": i.type.label(), "start": i.scheduled_start, "end": i.scheduled_end,
            "wanted_by": i.wanted_by, "attempts": i.attempts}


class PlanningView(APIView):
    """GET /field/planning?entity=&day= — F11."""

    def get(self, request):
        e, day = _entity(request), _day(request)
        data = selectors.planning(request.user, e, day)
        techs = s.TechnicianSerializer(data["technicians"], many=True).data
        return Response({"day": day, "technicians": [{**t, "slots": [_slot(i) for i in data["slots"].get(
            t["user_id"], [])]} for t in techs], "queue": [_slot(i) for i in data["queue"]]})


class MyDayView(APIView):
    """GET /field/my-day?day= — F06, the technician's own interventions."""

    def get(self, request):
        day = _day(request)
        rows = selectors.my_day(request.user, day)
        return Response({"day": day, "data": s.InterventionDetailSerializer(rows, many=True,
                                                                             context={"request": request}).data})


class SiteViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = s.SiteSerializer

    def get_queryset(self):
        u = self.request.user
        qs = ServiceSite.objects.select_related("customer")
        ents = [e.pk for e in accessible_entities(u)
                if has_perm(u, perms.MANAGE, entity_id=e.pk) or has_perm(u, perms.DISPATCH, entity_id=e.pk)
                or has_perm(u, perms.VIEW, entity_id=e.pk)]
        qs = qs.filter(entity_id__in=ents)
        if self.action != "list":
            return qs
        p = self.request.query_params
        if entity := p.get("entity"):
            qs = qs.filter(entity_id=entity)
        if customer := p.get("customer"):
            qs = qs.filter(customer_id=customer)
        if p.get("state", "active") == "active":
            qs = qs.filter(is_active=True)
        if q := p.get("q"):
            qs = qs.filter(Q(name__icontains=q) | Q(city__icontains=q) | Q(customer__name__icontains=q))
        return qs

    def create(self, request):
        d = {k: request.data[k] for k in res.SITE_FIELDS if k in request.data}
        entity_id = int(request.data.get("entity_id") or 0)
        ensure_perm(request.user, perms.MANAGE, entity_id=entity_id)
        site = res.create_site(actor=request.user, entity_id=entity_id,
                               customer_id=request.data.get("customer_id"), **d)
        return Response(self.get_serializer(site).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        site = get_object_or_404(self.get_queryset(), pk=pk)
        return Response(self.get_serializer(res.update_site(actor=request.user, site=site,
                                                            changes=dict(request.data))).data)


class CustomerSitesView(APIView):
    """GET /field/customer-sites?entity=&customer= — sites offered when requesting (no personal fields)."""

    def get(self, request):
        e = _entity(request)
        ensure_perm(request.user, perms.REQUEST, entity_id=e)
        qs = ServiceSite.objects.filter(entity_id=e, customer_id=request.query_params.get("customer"), is_active=True)
        return Response([{"id": str(x.id), "name": x.name, "city": x.city} for x in qs])


class TechnicianView(APIView):
    """POST /field/technicians — declare or update (F03)."""

    def post(self, request):
        d = request.data
        t = res.save_technician(actor=request.user, entity_id=int(d.get("entity_id") or 0),
                                user_id=int(d.get("user_id") or 0), skills=d.get("skills"),
                                unit_id=d.get("unit_id") or None, color=str(d.get("color", "") or ""),
                                is_active=d.get("is_active", True) not in (False, "false", "0"))
        return Response(s.TechnicianSerializer(t).data, status=status.HTTP_201_CREATED)


class TypeView(APIView):
    """POST /field/types — create or update a type by code (F02)."""

    def post(self, request):
        d = request.data
        t = res.save_type(actor=request.user, entity_id=int(d.get("entity_id") or 0), code=str(d.get("code", "")),
                          labels=d.get("labels") or {}, prefix=str(d.get("prefix", "")),
                          kind=d.get("kind") or ServiceType.Kind.CORRECTIVE,
                          duration_minutes=d.get("duration_minutes"), skill=str(d.get("skill", "") or ""),
                          requires_signature=d.get("requires_signature"), checklist=d.get("checklist"),
                          is_active=d.get("is_active", True) not in (False, "false", "0"),
                          hourly_rate=d.get("hourly_rate"))
        return Response(_type_row(t), status=status.HTTP_201_CREATED)


class ReportView(APIView):
    """GET /field/reports/<code>?entity=&start=&end= — R01–R04."""

    def get(self, request, code: str):
        e = _entity(request)
        ensure_perm(request.user, perms.REPORT, entity_id=e)
        today = timezone.localdate()
        try:
            start = dt.date.fromisoformat(request.query_params.get("start") or today.replace(day=1).isoformat())
            end = dt.date.fromisoformat(request.query_params.get("end") or today.isoformat())
        except ValueError:
            raise ValidationError({"start": ["Use YYYY-MM-DD."]}) from None
        reports = {"activity": selectors.report_activity, "service": selectors.report_service,
                   "times": selectors.report_times, "parts": selectors.report_parts}
        if code not in reports:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(reports[code](e, start, end))
