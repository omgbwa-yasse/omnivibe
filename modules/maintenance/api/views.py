"""Thin views: validate input, call a service or selector, serialize. No business rule here."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import slugify
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from omni.core.audit import history
from omni.core.permissions import accessible_entities, ensure_perm, filter_queryset
from omni.core.serializers import HistorySerializer

from .. import defaults, selectors
from .. import permissions as perms
from ..models import (
    EquipmentType,
    FailureCause,
    FailureMode,
    Location,
    MaintenancePlan,
    MaintenanceRequest,
    Meter,
    Remedy,
    SparePart,
    TaskList,
    TaskListStep,
    WorkOrderOperation,
)
from ..services import assets as asset_svc
from ..services import work as svc
from . import serializers as s


def _data(serializer_class, request, partial: bool = False) -> dict:
    ser = serializer_class(data=request.data, partial=partial)
    ser.is_valid(raise_exception=True)
    return dict(ser.validated_data)


def _entity(request) -> int:
    """Entity of a list request: `?entity=` must be accessible."""
    raw = request.query_params.get("entity") or request.headers.get("X-Omni-Entity")
    if not raw or not accessible_entities(request.user).filter(pk=raw).exists():
        raise ValidationError({"entity": [_msg()]})
    return int(raw)


def _msg() -> str:
    from django.utils.translation import gettext as _
    return _("Choose an entity you have access to.")


# ── Reference lists ───────────────────────────────────────────────────────────────────────
class ReferenceViewSet(viewsets.ViewSet):
    """GET /maintenance/references/{list}?entity= ; POST to add (admin) ; POST /install-defaults."""
    MODELS = {"equipment-types": EquipmentType, "failure-modes": FailureMode, "failure-causes": FailureCause,
              "remedies": Remedy}

    def list(self, request):
        entity = _entity(request)
        return Response({name: (s.EquipmentTypeSerializer if name == "equipment-types" else s.ReferenceSerializer)(
            model.objects.filter(entity_id=entity).order_by("order", "code"), many=True).data
            for name, model in self.MODELS.items()})

    @action(detail=False, methods=["post"], url_path="equipment-types")
    def add_type(self, request):
        entity = int(request.data.get("entity_id") or 0)
        ensure_perm(request.user, perms.ADMIN, entity_id=entity)
        ser = s.EquipmentTypeWriteSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        obj = ser.save(entity_id=entity)
        return Response(s.EquipmentTypeSerializer(obj).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], url_path=r"(?P<kind>failure-modes|failure-causes|remedies)")
    def add_simple(self, request, kind=None):
        """Add a failure mode, cause or remedy: {entity_id, code, label}."""
        entity = int(request.data.get("entity_id") or 0)
        ensure_perm(request.user, perms.ADMIN, entity_id=entity)
        code, label = slugify(str(request.data.get("code", ""))), str(request.data.get("label", "")).strip()
        if not code or not label:
            raise ValidationError({"code": ["Code and label are required."]})
        model = self.MODELS[kind]
        if model.objects.filter(entity_id=entity, code=code).exists():
            raise ValidationError({"code": ["This code already exists."]})
        obj = model.objects.create(entity_id=entity, code=code[:40], labels={"fr": label, "en": label},
                                   order=model.objects.filter(entity_id=entity).count() + 1)
        return Response(s.ReferenceSerializer(obj).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], url_path=r"(?P<kind>[a-z-]+)/(?P<ref_id>\d+)/toggle")
    def toggle(self, request, kind=None, ref_id=None):
        """Archive or restore a value (never delete: T6)."""
        model = self.MODELS.get(kind)
        if model is None:
            raise ValidationError({"kind": ["Unknown list."]})
        obj = get_object_or_404(model, pk=ref_id)
        ensure_perm(request.user, perms.ADMIN, entity_id=obj.entity_id)
        obj.is_active = not obj.is_active
        obj.save(update_fields=["is_active"])
        return Response(s.ReferenceSerializer(obj).data)

    @action(detail=False, methods=["post"], url_path="install-defaults")
    def install_defaults(self, request):
        """T11 — idempotent defaults; returns the counts of created values."""
        entity = int(request.data.get("entity_id") or 0)
        ensure_perm(request.user, perms.ADMIN, entity_id=entity)
        from omni.core.models import Entity
        return Response(defaults.install(get_object_or_404(Entity, pk=entity)))


# ── Sites, locations, parts, task lists ───────────────────────────────────────────────────
class SiteViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = s.SiteSerializer

    def get_queryset(self):
        qs = selectors.visible_sites(self.request.user)
        if entity := self.request.query_params.get("entity"):
            qs = qs.filter(entity_id=entity)
        return qs

    def create(self, request):
        d = _data(s.SiteSerializer, request)
        site = asset_svc.create_site(actor=request.user, entity_id=int(request.data.get("entity_id") or 0),
                                     code=d["code"], name=d["name"], unit_id=d["unit_id"],
                                     address=d.get("address", ""))
        return Response(s.SiteSerializer(site).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get", "post"])
    def locations(self, request, pk=None):
        site = get_object_or_404(self.get_queryset(), pk=pk)
        if request.method == "GET":
            return Response(s.LocationSerializer(site.locations.all(), many=True).data)
        d = _data(s.LocationSerializer, request)
        parent = Location.objects.filter(pk=d.get("parent_id")).first() if d.get("parent_id") else None
        loc = asset_svc.create_location(actor=request.user, site=site, code=d["code"], name=d["name"],
                                        kind=d.get("kind", Location.Kind.AREA), parent=parent)
        return Response(s.LocationSerializer(loc).data, status=status.HTTP_201_CREATED)


class SparePartViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = s.SparePartSerializer

    def get_queryset(self):
        qs = filter_queryset(SparePart.objects.all(), self.request.user, perms.VIEW)
        if entity := self.request.query_params.get("entity"):
            qs = qs.filter(entity_id=entity)
        if q := self.request.query_params.get("q"):
            qs = qs.filter(name__icontains=q) | qs.filter(code__icontains=q)
        return qs

    def create(self, request):
        d = _data(s.SparePartSerializer, request)
        part = asset_svc.create_spare_part(actor=request.user, entity_id=d["entity_id"], code=d["code"],
                                           name=d["name"], unit=d.get("unit", "pc"),
                                           unit_cost=d.get("unit_cost") or 0)
        return Response(s.SparePartSerializer(part).data, status=status.HTTP_201_CREATED)


class TaskListViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = s.TaskListSerializer

    def get_queryset(self):
        qs = filter_queryset(TaskList.objects.prefetch_related("steps"), self.request.user, perms.VIEW)
        if entity := self.request.query_params.get("entity"):
            qs = qs.filter(entity_id=entity)
        return qs

    def create(self, request):
        """Create a task list with its steps: {entity_id, name, estimated_minutes, steps: [{label, ...}]}."""
        d = _data(s.TaskListSerializer, request)
        ensure_perm(request.user, perms.MANAGE_ASSETS, entity_id=d["entity_id"])
        steps = request.data.get("steps") or []
        if not isinstance(steps, list) or not all(isinstance(x, dict) and str(x.get("label", "")).strip()
                                                  for x in steps):
            raise ValidationError({"steps": ["Each step needs a label."]})
        tl = TaskList.objects.create(entity_id=d["entity_id"], name=d["name"],
                                     estimated_minutes=d.get("estimated_minutes") or 0, created_by=request.user)
        for i, x in enumerate(steps, 1):
            TaskListStep.objects.create(entity_id=tl.entity_id, task_list=tl, order=i, label=str(x["label"])[:300],
                                        mandatory=bool(x.get("mandatory", True)),
                                        expects_measure=bool(x.get("expects_measure", False)))
        return Response(s.TaskListSerializer(tl).data, status=status.HTTP_201_CREATED)


# ── Equipment ─────────────────────────────────────────────────────────────────────────────
class EquipmentViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = s.EquipmentSerializer

    def get_queryset(self):
        qs = selectors.visible_equipment(self.request.user)
        if self.action == "list":
            return selectors.filter_equipment(qs, self.request.query_params)
        return qs.prefetch_related("meters")

    def retrieve(self, request, *args, **kwargs):
        return Response(s.EquipmentDetailSerializer(self.get_object()).data)

    def create(self, request):
        d = _data(s.EquipmentWriteSerializer, request)
        for f in ("entity_id", "name", "type_id", "site_id"):
            if f not in d:
                raise ValidationError({f: ["This field is required."]})
        eq = asset_svc.create_equipment(actor=request.user, entity_id=d.pop("entity_id"), name=d.pop("name"),
                                        type_id=d.pop("type_id"), site_id=d.pop("site_id"), **d)
        return Response(s.EquipmentDetailSerializer(eq).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        d = _data(s.EquipmentWriteSerializer, request, partial=True)
        for f in ("entity_id", "type_id", "site_id"):
            if f in d:
                raise ValidationError({f: ["This field cannot be changed."]})
        return Response(s.EquipmentDetailSerializer(
            asset_svc.update_equipment(actor=request.user, equipment=self.get_object(), changes=d)).data)

    @action(detail=True, methods=["post"], url_path="set-status")
    def set_status(self, request, pk=None):
        eq = asset_svc.set_equipment_status(actor=request.user, equipment=self.get_object(),
                                            status=str(request.data.get("status", "")),
                                            reason=str(request.data.get("reason", "")))
        return Response(s.EquipmentDetailSerializer(eq).data)

    @action(detail=True, methods=["post"])
    def scrap(self, request, pk=None):
        d = _data(s.ReasonSerializer, request)
        return Response(s.EquipmentDetailSerializer(
            asset_svc.scrap_equipment(actor=request.user, equipment=self.get_object(), reason=d["reason"])).data)

    @action(detail=True, methods=["post"])
    def move(self, request, pk=None):
        eq = self.get_object()
        loc_id = request.data.get("location_id")
        loc = get_object_or_404(Location, pk=loc_id, entity_id=eq.entity_id) if loc_id else None
        return Response(s.EquipmentDetailSerializer(asset_svc.move_equipment(
            actor=request.user, equipment=eq, location=loc, reason=str(request.data.get("reason", "")))).data)

    @action(detail=True, methods=["post"], url_path=r"meters/(?P<meter_id>[^/.]+)/readings")
    def reading(self, request, pk=None, meter_id=None):
        eq = self.get_object()
        meter = get_object_or_404(Meter, pk=meter_id, equipment=eq)
        r = asset_svc.record_meter_reading(actor=request.user, meter=meter, value=request.data.get("value"),
                                           note=str(request.data.get("note", "")))
        return Response({"id": str(r.id), "value": str(r.value), "read_at": r.read_at}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        eq = self.get_object()
        return Response({
            "work_orders": s.WorkOrderSerializer(eq.work_orders.order_by("-created_at")[:100], many=True,
                                                 context={"request": request}).data,
            "moves": [{"from": str(m.from_location or ""), "to": str(m.to_location or ""), "reason": m.reason,
                       "at": m.created_at} for m in eq.moves.select_related("from_location", "to_location")],
            "journal": HistorySerializer(history(eq), many=True).data,
        })


# ── Requests ──────────────────────────────────────────────────────────────────────────────
class RequestViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = s.RequestSerializer

    def get_queryset(self):
        qs = selectors.visible_requests(self.request.user)
        p = self.request.query_params
        if entity := p.get("entity"):
            qs = qs.filter(entity_id=entity)
        if st := p.get("status"):
            qs = qs.filter(status__in=st.split(","))
        return qs

    def create(self, request):
        d = _data(s.RequestCreateSerializer, request)
        req = svc.create_request(actor=request.user, **d)
        return Response(s.RequestSerializer(req, context={"request": request}).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        d = _data(s.AcceptSerializer, request)
        wo = svc.accept_request(actor=request.user, request=self.get_object(), **d)
        return Response(s.WorkOrderDetailSerializer(wo, context={"request": request}).data,
                        status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        d = _data(s.ReasonSerializer, request)
        req = svc.reject_request(actor=request.user, request=self.get_object(), reason=d["reason"])
        return Response(s.RequestSerializer(req, context={"request": request}).data)


# ── Work orders ───────────────────────────────────────────────────────────────────────────
class WorkOrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """One POST action per transition of docs/05-etats.md; no delete."""
    serializer_class = s.WorkOrderSerializer

    def get_queryset(self):
        qs = selectors.visible_work_orders(self.request.user)
        if self.action == "list":
            return selectors.filter_work_orders(qs, self.request.query_params, self.request.user)
        return qs.prefetch_related("operations", "labor__technician", "part_usages__part")

    @action(detail=True, methods=["get"])
    def pdf(self, request, pk=None):
        """Printable work order sheet."""
        from django.http import HttpResponse
        wo = self.get_object()
        resp = HttpResponse(svc.work_order_pdf(wo=wo), content_type="application/pdf")
        resp["Content-Disposition"] = f'inline; filename="{wo.number}.pdf"'
        return resp

    def _detail(self, wo, code=status.HTTP_200_OK) -> Response:
        wo = self.get_queryset().filter(pk=wo.pk).first() or wo
        return Response(s.WorkOrderDetailSerializer(wo, context=self.get_serializer_context()).data, status=code)

    def retrieve(self, request, *args, **kwargs):
        return self._detail(self.get_object())

    def create(self, request):
        d = _data(s.WorkOrderCreateSerializer, request)
        return self._detail(svc.create_work_order(actor=request.user, **d), status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        d = _data(s.WorkOrderUpdateSerializer, request, partial=True)
        extra = set(request.data) - set(s.WorkOrderUpdateSerializer().fields)
        d.update({k: request.data[k] for k in extra})
        return self._detail(svc.update_work_order(actor=request.user, work_order=self.get_object(), changes=d))

    @action(detail=True, methods=["post"])
    def plan(self, request, pk=None):
        d = _data(s.PlanActionSerializer, request)
        return self._detail(svc.plan_work_order(actor=request.user, work_order=self.get_object(), **d))

    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        return self._detail(svc.start_work_order(actor=request.user, work_order=self.get_object()))

    @action(detail=True, methods=["post"])
    def hold(self, request, pk=None):
        d = _data(s.ReasonSerializer, request)
        return self._detail(svc.hold_work_order(actor=request.user, work_order=self.get_object(), reason=d["reason"]))

    @action(detail=True, methods=["post"])
    def resume(self, request, pk=None):
        return self._detail(svc.resume_work_order(actor=request.user, work_order=self.get_object()))

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        d = _data(s.CompleteSerializer, request)
        return self._detail(svc.complete_work_order(actor=request.user, work_order=self.get_object(), **d))

    @action(detail=True, methods=["post"])
    def validate(self, request, pk=None):
        return self._detail(svc.validate_work_order(actor=request.user, work_order=self.get_object()))

    @action(detail=True, methods=["post"])
    def reopen(self, request, pk=None):
        d = _data(s.ReasonSerializer, request)
        return self._detail(svc.reopen_work_order(actor=request.user, work_order=self.get_object(),
                                                  reason=d["reason"]))

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        d = _data(s.ReasonSerializer, request)
        return self._detail(svc.cancel_work_order(actor=request.user, work_order=self.get_object(),
                                                  reason=d["reason"]))

    @action(detail=True, methods=["post"])
    def operations(self, request, pk=None):
        d = _data(s.OperationAddSerializer, request)
        wo = self.get_object()
        svc.add_operation(actor=request.user, work_order=wo, **d)
        return self._detail(wo, status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path=r"operations/(?P<op_id>[^/.]+)/record")
    def record_operation(self, request, pk=None, op_id=None):
        wo = self.get_object()
        op = get_object_or_404(WorkOrderOperation, pk=op_id, work_order=wo)
        svc.record_operation(actor=request.user, operation=op, **_data(s.OperationRecordSerializer, request))
        return self._detail(wo)

    @action(detail=True, methods=["post"])
    def labor(self, request, pk=None):
        wo = self.get_object()
        svc.add_labor(actor=request.user, work_order=wo, **_data(s.LaborAddSerializer, request))
        return self._detail(wo, status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def parts(self, request, pk=None):
        wo = self.get_object()
        d = _data(s.PartAddSerializer, request)
        part = get_object_or_404(SparePart, pk=d["part_id"], entity_id=wo.entity_id)
        svc.add_part_usage(actor=request.user, work_order=wo, part=part, quantity=d["quantity"])
        return self._detail(wo, status.HTTP_201_CREATED)

    @extend_schema(responses=HistorySerializer(many=True))
    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        return Response(HistorySerializer(history(self.get_object()), many=True).data)


# ── Plans ─────────────────────────────────────────────────────────────────────────────────
class PlanViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = s.PlanSerializer

    def get_queryset(self):
        qs = selectors.visible_plans(self.request.user)
        p = self.request.query_params
        if entity := p.get("entity"):
            qs = qs.filter(entity_id=entity)
        if eq := p.get("equipment"):
            qs = qs.filter(equipment_id=eq)
        if p.get("active", "true") == "true":
            qs = qs.filter(is_active=True)
        return qs

    def create(self, request):
        d = _data(s.PlanWriteSerializer, request)
        if "entity_id" not in d:
            raise ValidationError({"entity_id": ["This field is required."]})
        return Response(s.PlanSerializer(svc.save_plan(actor=request.user, **d)).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        plan = self.get_object()
        d = _data(s.PlanWriteSerializer, request)
        d.pop("entity_id", None)
        return Response(s.PlanSerializer(svc.save_plan(actor=request.user, entity_id=plan.entity_id, plan=plan,
                                                       **d)).data)

    @action(detail=False, methods=["post"])
    def generate(self, request):
        """A12 on demand for one entity (needs plan_work)."""
        entity = int(request.data.get("entity_id") or 0)
        ensure_perm(request.user, perms.PLAN, entity_id=entity)
        created = svc.generate_due_preventive(entity_id=entity)
        return Response({"created": [w.number for w in created]})


# ── Reports R01–R06 ───────────────────────────────────────────────────────────────────────
class ReportView(APIView):
    """GET /maintenance/reports/{code}?entity=&start=&end= — R01 backlog, R02/R03/R06 reliability,
    R04 preventive, R05 costs."""

    def get(self, request, code: str):
        entity = _entity(request)
        ensure_perm(request.user, perms.REPORT, entity_id=entity)
        today = timezone.localdate()
        try:
            start = dt.date.fromisoformat(request.query_params.get("start") or f"{today:%Y}-01-01")
            end = dt.date.fromisoformat(request.query_params.get("end") or today.isoformat())
        except ValueError:
            raise ValidationError({"start": ["Use the YYYY-MM-DD format."]}) from None
        if code == "backlog":
            return Response(selectors.backlog(entity))
        if code == "reliability":
            return Response(selectors.reliability(entity, start, end, request.query_params.get("equipment")))
        if code == "preventive":
            return Response(selectors.preventive_ratio(entity, start, end))
        if code == "costs":
            return Response(selectors.costs_by_equipment(entity, start, end))
        return Response({"message": "Unknown report."}, status=status.HTTP_404_NOT_FOUND)


__all__ = ["EquipmentViewSet", "MaintenancePlan", "MaintenanceRequest", "PlanViewSet", "ReferenceViewSet",
           "ReportView", "RequestViewSet", "SiteViewSet", "SparePartViewSet", "TaskListViewSet", "WorkOrderViewSet"]
