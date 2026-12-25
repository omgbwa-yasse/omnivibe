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
from omni.core.models import Entity
from omni.core.permissions import accessible_entities, ensure_perm
from omni.core.serializers import HistorySerializer

from .. import defaults, selectors
from .. import permissions as perms
from ..models import Asset, AssetType, LicenseSeat, SlaRule, Software, TicketCategory
from ..services import config as cfg
from ..services import inventory as inv
from ..services import tickets as svc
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


class ReferenceView(APIView):
    """GET /helpdesk/references?entity= — categories, SLA rules, asset types. POST install-defaults (admin)."""

    def get(self, request):
        entity = _entity(request)
        return Response({
            "categories": [{"id": c.id, "code": c.code, "label": c.label(), "team_id": c.team_id,
                            "is_active": c.is_active} for c in TicketCategory.objects.filter(entity_id=entity)],
            "sla_rules": [{"id": str(r.pk), "category_id": r.category_id, "priority": r.priority,
                           "response_hours": r.response_hours,
                           "resolution_hours": r.resolution_hours} for r in SlaRule.objects.filter(entity_id=entity)],
            "asset_types": [{"id": x.id, "code": x.code, "label": x.label(), "prefix": x.prefix,
                             "is_workstation": x.is_workstation,
                             "is_active": x.is_active} for x in AssetType.objects.filter(entity_id=entity)],
        })

    def post(self, request):
        entity = int(request.data.get("entity_id") or 0)
        ensure_perm(request.user, perms.ADMIN, entity_id=entity)
        return Response(defaults.install(get_object_or_404(Entity, pk=entity)))


def _int(v) -> int:
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


class ConfigView(APIView):
    """POST /helpdesk/config/{categories|asset-types} add · …/{id}/toggle · categories/{id}/team ·
    POST /helpdesk/config/sla (upsert) · DELETE /helpdesk/config/sla/{id}."""

    def post(self, request, kind: str, obj_id: int | None = None, op: str = ""):
        d = request.data
        if kind == "sla":
            rule = cfg.save_sla(actor=request.user, entity_id=_int(d.get("entity_id")),
                                category_id=d.get("category_id") or None, priority=str(d.get("priority", "")),
                                response_hours=_int(d.get("response_hours")),
                                resolution_hours=_int(d.get("resolution_hours")))
            return Response({"id": str(rule.pk)}, status=status.HTTP_201_CREATED)
        if kind not in cfg.KINDS:
            return Response({"message": "Not found"}, status=status.HTTP_404_NOT_FOUND)
        if obj_id is None:
            obj = cfg.add_reference(actor=request.user, entity_id=_int(d.get("entity_id")), kind=kind,
                                    code=str(d.get("code", "")), label=str(d.get("label", "")),
                                    team_id=d.get("team_id") or None, prefix=str(d.get("prefix", "")),
                                    is_workstation=str(d.get("is_workstation", "")).lower() in ("1", "true", "on"))
            return Response({"id": obj.pk}, status=status.HTTP_201_CREATED)
        if op == "team" and kind == "categories":
            obj = cfg.set_category_team(actor=request.user, category=get_object_or_404(TicketCategory, pk=obj_id),
                                        team_id=d.get("team_id") or None)
        else:
            obj = cfg.toggle_reference(actor=request.user, kind=kind, obj_id=obj_id)
        return Response({"id": obj.pk, "is_active": obj.is_active})

    def delete(self, request, kind: str, obj_id=None, op: str = ""):
        if kind != "sla":
            return Response({"message": "Not found"}, status=status.HTTP_404_NOT_FOUND)
        cfg.delete_sla(actor=request.user, rule=get_object_or_404(SlaRule, pk=obj_id))
        return Response(status=status.HTTP_204_NO_CONTENT)


class TicketViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """One POST per transition of docs/05-etats.md; no delete."""
    serializer_class = s.TicketSerializer

    def get_queryset(self):
        qs = selectors.visible_tickets(self.request.user)
        if self.action == "list":
            return selectors.filter_tickets(qs, self.request.query_params, self.request.user)
        return qs

    def _detail(self, t, code=status.HTTP_200_OK):
        t = self.get_queryset().filter(pk=t.pk).first() or t
        return Response(s.TicketDetailSerializer(t, context=self.get_serializer_context()).data, status=code)

    def retrieve(self, request, *args, **kwargs):
        return self._detail(self.get_object())

    def create(self, request):
        return self._detail(svc.create_ticket(actor=request.user, **_data(s.TicketCreateSerializer, request)),
                            status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        return self._detail(svc.assign_ticket(actor=request.user, ticket=self.get_object(),
                                              **_data(s.AssignSerializer, request)))

    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        return self._detail(svc.start_ticket(actor=request.user, ticket=self.get_object()))

    @action(detail=True, methods=["post"])
    def wait(self, request, pk=None):
        d = _data(s.TextSerializer, request)
        return self._detail(svc.wait_ticket(actor=request.user, ticket=self.get_object(), message=d["text"]))

    @action(detail=True, methods=["post"])
    def resume(self, request, pk=None):
        return self._detail(svc.resume_ticket(actor=request.user, ticket=self.get_object()))

    @action(detail=True, methods=["post"])
    def resolve(self, request, pk=None):
        d = _data(s.TextSerializer, request)
        return self._detail(svc.resolve_ticket(actor=request.user, ticket=self.get_object(), resolution=d["text"]))

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        return self._detail(svc.close_ticket(actor=request.user, ticket=self.get_object(),
                                             **_data(s.CloseSerializer, request)))

    @action(detail=True, methods=["post"])
    def reopen(self, request, pk=None):
        d = _data(s.TextSerializer, request)
        return self._detail(svc.reopen_ticket(actor=request.user, ticket=self.get_object(), reason=d["text"]))

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        d = _data(s.TextSerializer, request)
        return self._detail(svc.cancel_ticket(actor=request.user, ticket=self.get_object(), reason=d["text"]))

    @action(detail=True, methods=["post"])
    def comments(self, request, pk=None):
        t = self.get_object()
        svc.add_comment(actor=request.user, ticket=t, **_data(s.CommentSerializer, request))
        return self._detail(t, status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        t = self.get_object()
        if not selectors.is_agent(request.user, t):
            return Response([])
        return Response(HistorySerializer(history(t), many=True).data)


class AssetViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = s.AssetSerializer

    def get_queryset(self):
        qs = selectors.visible_assets(self.request.user)
        p = self.request.query_params
        if entity := p.get("entity"):
            qs = qs.filter(entity_id=entity)
        if p.get("mine") == "true":
            qs = qs.filter(holder_id=self.request.user.pk)
        if st := p.get("status"):
            qs = qs.filter(status__in=st.split(","))
        elif p.get("include_retired") != "true":
            qs = qs.exclude(status=Asset.Status.RETIRED)
        if q := (p.get("q") or "").strip():
            qs = qs.filter(name__icontains=q) | qs.filter(tag__icontains=q) | qs.filter(serial_number__icontains=q)
        return qs

    def create(self, request):
        d = _data(s.AssetWriteSerializer, request)
        for f in ("entity_id", "name", "type_id"):
            if f not in d:
                raise ValidationError({f: ["This field is required."]})
        a = inv.create_asset(actor=request.user, entity_id=d.pop("entity_id"), name=d.pop("name"),
                             type_id=d.pop("type_id"), **d)
        return Response(s.AssetSerializer(a).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        d = _data(s.AssetWriteSerializer, request, partial=True)
        for f in ("entity_id", "type_id"):
            if f in d:
                raise ValidationError({f: ["This field cannot be changed."]})
        return Response(s.AssetSerializer(inv.update_asset(actor=request.user, asset=self.get_object(),
                                                           changes=d)).data)

    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        a = inv.assign_asset(actor=request.user, asset=self.get_object(), user_id=int(request.data.get("user_id") or 0),
                             note=str(request.data.get("note", "")))
        return Response(s.AssetSerializer(a).data)

    @action(detail=True, methods=["post"], url_path="return")
    def return_(self, request, pk=None):
        return Response(s.AssetSerializer(inv.return_asset(actor=request.user, asset=self.get_object())).data)

    @action(detail=True, methods=["post"], url_path="set-status")
    def set_status(self, request, pk=None):
        a = inv.set_asset_status(actor=request.user, asset=self.get_object(), status=str(request.data.get("status")),
                                 reason=str(request.data.get("reason", "")))
        return Response(s.AssetSerializer(a).data)

    @action(detail=True, methods=["post"])
    def retire(self, request, pk=None):
        a = inv.retire_asset(actor=request.user, asset=self.get_object(), reason=str(request.data.get("reason", "")))
        return Response(s.AssetSerializer(a).data)

    @action(detail=True, methods=["get"], url_path="assignments")
    def assignments(self, request, pk=None):
        a = self.get_object()
        return Response([{"user": s._name(x.user), "assigned_on": x.assigned_on, "returned_on": x.returned_on,
                          "note": x.note} for x in a.assignments.select_related("user")])


class LicenseViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = s.LicenseSerializer

    def get_queryset(self):
        qs = selectors.visible_licenses(self.request.user)
        if entity := self.request.query_params.get("entity"):
            qs = qs.filter(entity_id=entity)
        return qs

    def create(self, request):
        d = _data(s.LicenseCreateSerializer, request)
        entity_id = d.pop("entity_id")
        ensure_perm(request.user, perms.MANAGE_LICENSES, entity_id=entity_id)
        name, publisher = d.pop("software_name").strip(), d.pop("publisher").strip()
        sw = Software.objects.filter(entity_id=entity_id, name=name, publisher=publisher).first() or \
            inv.create_software(actor=request.user, entity_id=entity_id, name=name, publisher=publisher)
        lic = inv.create_license(actor=request.user, software=sw, **d)
        return Response(s.LicenseSerializer(lic, context=self.get_serializer_context()).data,
                        status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def seats(self, request, pk=None):
        lic = self.get_object()
        asset_id = request.data.get("asset_id")
        asset = get_object_or_404(Asset, pk=asset_id, entity_id=lic.entity_id) if asset_id else None
        user_id = request.data.get("user_id")
        inv.assign_seat(actor=request.user, license=lic, user_id=int(user_id) if user_id else None, asset=asset)
        return Response(s.LicenseSerializer(lic, context=self.get_serializer_context()).data,
                        status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path=r"seats/(?P<seat_id>[^/.]+)/release")
    def release(self, request, pk=None, seat_id=None):
        lic = self.get_object()
        inv.release_seat(actor=request.user, seat=get_object_or_404(LicenseSeat, pk=seat_id, license=lic))
        return Response(s.LicenseSerializer(lic, context=self.get_serializer_context()).data)


class ReportView(APIView):
    """GET /helpdesk/reports/{backlog|sla|licenses}?entity=&start=&end=."""

    def get(self, request, code: str):
        entity = _entity(request)
        ensure_perm(request.user, perms.REPORT, entity_id=entity)
        today = timezone.localdate()
        try:
            start = dt.date.fromisoformat(request.query_params.get("start") or f"{today:%Y-%m}-01")
            end = dt.date.fromisoformat(request.query_params.get("end") or today.isoformat())
        except ValueError:
            raise ValidationError({"start": ["Use the YYYY-MM-DD format."]}) from None
        if code == "backlog":
            return Response(selectors.report_backlog(entity))
        if code == "sla":
            return Response(selectors.report_sla(entity, start, end))
        if code == "licenses":
            return Response(selectors.report_licenses(entity))
        return Response({"message": "Unknown report."}, status=status.HTTP_404_NOT_FOUND)
