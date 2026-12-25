"""Thin API of the webhooks (module 7)."""
from __future__ import annotations

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from omni.core.permissions import accessible_entities, ensure_perm
from omni.events import bus

from . import webhooks as svc
from .models import Delivery, Webhook


class WebhookInput(serializers.Serializer):
    name = serializers.CharField(max_length=100, required=False)
    url = serializers.URLField(max_length=500, required=False)
    events = serializers.ListField(child=serializers.CharField(max_length=100), required=False)
    is_active = serializers.BooleanField(required=False)


def _out(h: Webhook) -> dict:
    last = h.deliveries.first()
    return {"id": h.pk, "entity_id": h.entity_id, "name": h.name, "url": h.url, "events": h.events,
            "is_active": h.is_active, "created_at": h.created_at,
            "last_delivery": _delivery(last) if last else None}


def _delivery(d: Delivery) -> dict:
    return {"id": str(d.id), "event": d.event, "status": d.status, "attempts": d.attempts,
            "response_code": d.response_code, "error": d.error, "created_at": d.created_at,
            "delivered_at": d.delivered_at, "next_attempt_at": d.next_attempt_at}


def _entity(request, raw) -> int:
    try:
        entity_id = int(raw)
    except (TypeError, ValueError):
        raise serializers.ValidationError({"entity": ["Required."]}) from None
    if not accessible_entities(request.user).filter(pk=entity_id).exists():
        raise NotFound()
    ensure_perm(request.user, svc.PERM, entity_id=entity_id)
    return entity_id


def _hook(request, pk: int) -> Webhook:
    hook = get_object_or_404(Webhook, pk=pk, entity__in=accessible_entities(request.user))
    ensure_perm(request.user, svc.PERM, entity_id=hook.entity_id)
    return hook


@extend_schema(parameters=[OpenApiParameter("entity", int, required=True)], request=WebhookInput)
@api_view(["GET", "POST"])
def webhooks(request):
    if request.method == "POST":
        entity_id = _entity(request, request.data.get("entity"))
        s = WebhookInput(data=request.data)
        s.is_valid(raise_exception=True)
        hook, secret = svc.create_webhook(actor=request.user, entity_id=entity_id,
                                          name=s.validated_data.get("name", ""), url=s.validated_data.get("url", ""),
                                          events=s.validated_data.get("events", []))
        return Response({**_out(hook), "secret": secret}, status=201)
    entity_id = _entity(request, request.query_params.get("entity"))
    return Response([_out(h) for h in Webhook.objects.filter(entity_id=entity_id).prefetch_related("deliveries")])


@extend_schema(request=WebhookInput)
@api_view(["PATCH"])
def webhook_detail(request, pk: int):
    s = WebhookInput(data=request.data, partial=True)
    s.is_valid(raise_exception=True)
    return Response(_out(svc.update_webhook(actor=request.user, webhook=_hook(request, pk), **s.validated_data)))


@api_view(["POST"])
def rotate(request, pk: int):
    return Response({"secret": svc.rotate_secret(actor=request.user, webhook=_hook(request, pk))})


@api_view(["POST"])
def ping(request, pk: int):
    return Response(_delivery(svc.ping(actor=request.user, webhook=_hook(request, pk))))


@api_view(["GET"])
def deliveries(request, pk: int):
    hook = _hook(request, pk)
    return Response([_delivery(d) for d in hook.deliveries.all()[:100]])


@api_view(["GET"])
def events(request):
    """Catalogue of the events that can be subscribed to (modules loaded in this installation)."""
    return Response([{"event": e, "module": m} for e, m in sorted(bus.catalog.items())])
