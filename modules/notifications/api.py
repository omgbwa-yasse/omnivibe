"""Thin API of module 5: the current user's notifications only (A03, A04, A06)."""
from __future__ import annotations

from drf_spectacular.utils import OpenApiParameter, extend_schema
from django.db import models
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from omni.core.pagination import OmniPagination

from . import services
from omni.core.permissions import accessible_entities

from .models import Activity, Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "entity_id", "kind", "event", "title", "params", "link", "object_type", "object_id",
                  "created_at", "read_at"]


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    pagination_class = OmniPagination

    def get_queryset(self):
        qs = Notification.objects.filter(recipient=self.request.user)
        if self.request.query_params.get("unread") == "true":
            qs = qs.filter(read_at__isnull=True)
        return qs

    @extend_schema(parameters=[OpenApiParameter("unread", str, description="true")])
    def list(self, request, *args, **kwargs):
        """A06 — my notifications, most recent first."""
        return super().list(request, *args, **kwargs)

    @action(detail=False, methods=["get"], url_path="unread-count")
    def unread_count(self, request):
        return Response({"count": Notification.objects.filter(recipient=request.user, read_at__isnull=True).count()})

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def read(self, request, pk=None):
        """A03."""
        return Response(NotificationSerializer(services.mark_read(actor=request.user, notification_id=int(pk))).data)

    @extend_schema(request=None)
    @action(detail=False, methods=["post"], url_path="read-all")
    def read_all(self, request):
        """A04."""
        return Response({"updated": services.mark_all_read(actor=request.user)})

    @action(detail=False, methods=["get"])
    def activity(self, request):
        """Feed of what was created in the person's organisations, grouped by application (``?app=`` filters)."""
        qs = Activity.objects.filter(entity__in=accessible_entities(request.user))
        apps = {}
        for a, n in qs.values_list("app").annotate(n=models.Count("id")).values_list("app", "n"):
            apps[a] = n
        app = request.query_params.get("app")
        if app:
            qs = qs.filter(app=app)
        rows = qs.select_related("actor", "entity")[:200]
        return Response({"apps": [{"app": a, "count": n} for a, n in sorted(apps.items(), key=lambda x: -x[1])],
                         "data": [{"id": r.id, "app": r.app, "model": r.model, "action": r.action, "object_id": r.object_id,
                                   "label": r.label, "entity": r.entity.name, "created_at": r.created_at,
                                   "actor": (r.actor.get_full_name() or r.actor.username) if r.actor else ""}
                                  for r in rows]})
