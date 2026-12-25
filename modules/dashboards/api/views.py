"""Thin views: validate input, call a service or selector, serialize."""
from __future__ import annotations

import csv
import io

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from omni import indicators
from omni.core.permissions import PermissionDenied, accessible_entities, ensure_perm

from .. import permissions as perms
from .. import selectors
from ..models import Dashboard, IndicatorAlert, Period, Widget
from ..services import alerts as alert_svc
from ..services import boards as svc
from ..services.render import render_dashboard, render_widget
from . import serializers as s


def _entity(request) -> int:
    raw = request.query_params.get("entity") or (request.data.get("entity_id") if request.method != "GET" else None)
    if not raw or not str(raw).isdigit() or not accessible_entities(request.user).filter(pk=raw).exists():
        raise ValidationError({"entity": ["Choose an entity you have access to."]})
    return int(raw)


def _write(request, partial: bool = True) -> dict:
    ser = s.WidgetWriteSerializer(data=request.data, partial=partial)
    ser.is_valid(raise_exception=True)
    return dict(ser.validated_data)


class IndicatorsView(APIView):
    """F01 — GET /dashboards/indicators?entity= : the catalogue the reader may use."""

    def get(self, request):
        entity_id = _entity(request)
        return Response({"data": [s.indicator_row(i) for i in indicators.visible(request.user, entity_id)],
                         "periods": Period.values})


class IndicatorValueView(APIView):
    """GET /dashboards/indicators/<code>?entity=&period= — one value, under the reader's rights (RG01)."""

    def get(self, request, code: str):
        entity_id = _entity(request)
        period = request.query_params.get("period", "30d")
        if period not in Period.values:
            raise ValidationError({"period": ["Unknown period."]})
        try:
            val = indicators.compute(code, entity_id=entity_id, period=period, user=request.user)
        except indicators.UnknownIndicator:
            return Response(status=status.HTTP_404_NOT_FOUND)
        except PermissionError as exc:
            raise PermissionDenied(str(exc)) from None
        return Response({"code": code, "period": period, "value": val.value, "series": val.series, "rows": val.rows})


class HomeView(APIView):
    """F06 — GET /dashboards/home?entity= : the dashboard to open."""

    def get(self, request):
        d = selectors.home(request.user, _entity(request))
        return Response({"id": str(d.id) if d else None})


class DashboardViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = s.DashboardSerializer

    def get_queryset(self):
        if self.action == "list":
            entity_id = _entity(self.request)
            archived = self.request.query_params.get("archived") == "true"
            return selectors.visible_dashboards(self.request.user, entity_id, archived=archived) \
                .select_related("owner", "unit")
        ids = accessible_entities(self.request.user).values_list("pk", flat=True)
        qs = Dashboard.objects.filter(entity_id__in=ids).select_related("owner", "unit")
        user = self.request.user
        return qs.filter(Q(owner_id=user.pk) | ~Q(visibility=Dashboard.Visibility.PRIVATE))

    def get_object(self):
        d = super().get_object()
        if not selectors.can_see(self.request.user, d):
            raise PermissionDenied(perms.USE)
        return d

    def _out(self, d, code=status.HTTP_200_OK):
        return Response(self.get_serializer(d).data, status=code)

    def retrieve(self, request, *args, **kwargs):
        """F04 — the dashboard with its widgets computed for the reader."""
        d = self.get_object()
        return Response({**self.get_serializer(d).data, "widgets": render_dashboard(d, request.user)})

    def create(self, request):
        d = svc.create_dashboard(actor=request.user, entity_id=_entity(request), name=request.data.get("name", ""))
        return self._out(d, status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        return self._out(svc.rename_dashboard(actor=request.user, dashboard=self.get_object(),
                                              name=request.data.get("name", "")))

    def destroy(self, request, pk=None):
        svc.delete_dashboard(actor=request.user, dashboard=self.get_object())
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"])
    def share(self, request, pk=None):
        unit_id = request.data.get("unit_id")
        return self._out(svc.share_dashboard(
            actor=request.user, dashboard=self.get_object(), visibility=str(request.data.get("visibility", "")),
            unit_id=int(unit_id) if unit_id not in (None, "") else None,
            entity_default=str(request.data.get("is_entity_default", "")).lower() in ("true", "1", "on")))

    @action(detail=True, methods=["post"])
    def archive(self, request, pk=None):
        return self._out(svc.archive_dashboard(actor=request.user, dashboard=self.get_object()))

    @action(detail=True, methods=["post"])
    def restore(self, request, pk=None):
        return self._out(svc.restore_dashboard(actor=request.user, dashboard=self.get_object()))

    @action(detail=True, methods=["post"])
    def copy(self, request, pk=None):
        d = svc.copy_dashboard(actor=request.user, dashboard=self.get_object(), name=request.data.get("name", ""))
        return self._out(d, status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="set-default")
    def set_default(self, request, pk=None):
        svc.set_default(actor=request.user, dashboard=self.get_object())
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"])
    def widgets(self, request, pk=None):
        data = _write(request, partial=False)
        if "indicator" not in data:
            raise ValidationError({"indicator": ["This field is required."]})
        w = svc.add_widget(actor=request.user, dashboard=self.get_object(), indicator=data.pop("indicator"), **data)
        return Response(render_widget(w, request.user), status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def pdf(self, request, pk=None):
        from django.http import HttpResponse

        from ..services.reports import dashboard_pdf
        d = self.get_object()
        resp = HttpResponse(dashboard_pdf(d, request.user), content_type="application/pdf")
        resp["Content-Disposition"] = f'inline; filename="{d.name}.pdf"'
        return resp

    @action(detail=True, methods=["post"])
    def schedule(self, request, pk=None):
        from ..services.reports import set_schedule
        d = set_schedule(actor=request.user, dashboard=self.get_object(),
                         frequency=str(request.data.get("report_frequency", "")),
                         recipients=str(request.data.get("report_recipients", "")))
        return Response({"report_frequency": d.report_frequency, "report_recipients": d.report_recipients})

    @action(detail=True, methods=["post"])
    def reorder(self, request, pk=None):
        ids = request.data.get("ids")
        if not isinstance(ids, list):
            raise ValidationError({"ids": ["Give the list of widget ids."]})
        svc.reorder_widgets(actor=request.user, dashboard=self.get_object(), ids=ids)
        return Response(status=status.HTTP_204_NO_CONTENT)


class WidgetViewSet(viewsets.GenericViewSet):
    def get_object(self):
        w = get_object_or_404(Widget.objects.select_related("dashboard"), pk=self.kwargs["pk"])
        if not selectors.can_see(self.request.user, w.dashboard):
            raise PermissionDenied(perms.USE)
        return w

    def retrieve(self, request, pk=None):
        return Response(render_widget(self.get_object(), request.user))

    def partial_update(self, request, pk=None):
        data = _write(request)
        if "indicator" in data:
            raise ValidationError({"indicator": ["Remove the widget and add another one."]})
        w = svc.update_widget(actor=request.user, widget=self.get_object(), changes=data)
        return Response(render_widget(w, request.user))

    def destroy(self, request, pk=None):
        svc.remove_widget(actor=request.user, widget=self.get_object())
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get"])
    def csv(self, request, pk=None):
        """F09 — rows (or series) of the widget, under the reader's rights."""
        out = render_widget(self.get_object(), request.user)
        if out["status"] == "restricted":
            raise PermissionDenied(out["indicator"])
        buf = io.StringIO()
        rows = out["rows"] or [{"label": k, "value": v} for k, v in out["series"]] or \
            [{"label": out["label"], "value": out["value"]}]
        writer = csv.DictWriter(buf, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
        resp = HttpResponse(buf.getvalue(), content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="{out["indicator"]}.csv"'
        return resp


class AlertViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    """F08 — the reader's alerts (all of the entity for dashboards.admin)."""
    serializer_class = s.AlertSerializer

    def get_queryset(self):
        if self.action == "list":
            entity_id = _entity(self.request)
            qs = IndicatorAlert.objects.filter(entity_id=entity_id).prefetch_related("recipients")
            from omni.core.permissions import has_perm
            return qs if has_perm(self.request.user, perms.ADMIN, entity_id=entity_id) else \
                qs.filter(owner_id=self.request.user.pk)
        ids = accessible_entities(self.request.user).values_list("pk", flat=True)
        return IndicatorAlert.objects.filter(entity_id__in=ids)

    def create(self, request):
        d = request.data
        recipients = d.get("recipient_ids") or None
        a = alert_svc.create_alert(actor=request.user, entity_id=_entity(request),
                                   indicator=str(d.get("indicator", "")), operator=str(d.get("operator", "")),
                                   threshold=d.get("threshold"), period=str(d.get("period") or "today"),
                                   recipient_ids=[int(x) for x in recipients] if recipients else None)
        return Response(self.get_serializer(a).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        a = alert_svc.set_alert_active(actor=request.user, alert=self.get_object(),
                                       active=bool(request.data.get("is_active")))
        return Response(self.get_serializer(a).data)

    def destroy(self, request, pk=None):
        alert_svc.delete_alert(actor=request.user, alert=self.get_object())
        return Response(status=status.HTTP_204_NO_CONTENT)


class UsageView(APIView):
    """R01 — usage of the module, for its administrator."""

    def get(self, request):
        entity_id = _entity(request)
        ensure_perm(request.user, perms.ADMIN, entity_id=entity_id)
        qs = Dashboard.objects.filter(entity_id=entity_id)
        return Response({"dashboards": qs.filter(archived_at__isnull=True).count(),
                         "shared": qs.filter(archived_at__isnull=True).exclude(visibility="private").count(),
                         "archived": qs.filter(archived_at__isnull=False).count(),
                         "widgets": Widget.objects.filter(entity_id=entity_id).count(),
                         "alerts": IndicatorAlert.objects.filter(entity_id=entity_id, is_active=True).count(),
                         "indicators": len(indicators.all_indicators())})
