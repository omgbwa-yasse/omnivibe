"""API of the add-on: my messages (or the whole entity outbox for an administrator) and a test send."""
from __future__ import annotations

from django.core.exceptions import ValidationError
from django.urls import path
from rest_framework.decorators import api_view
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from omni.core import settings as st
from omni.core.permissions import accessible_entities, has_perm

from . import services as s
from .models import OutboundMessage


def _row(m: OutboundMessage) -> dict:
    return {"id": m.pk, "channel": m.channel, "phone": m.phone, "body": m.body, "status": m.status,
            "status_label": str(m.get_status_display()), "provider": m.provider, "error": m.error,
            "attempts": m.attempts, "source": m.source, "created_at": m.created_at, "sent_at": m.sent_at,
            "recipient": m.recipient.get_full_name() or m.recipient.username if m.recipient else ""}


def _entity(request) -> int:
    try:
        entity_id = int(request.query_params.get("entity") or request.data.get("entity"))
    except (TypeError, ValueError):
        raise PermissionDenied("entity") from None
    if not accessible_entities(request.user).filter(pk=entity_id).exists():
        raise PermissionDenied()
    return entity_id


@api_view(["GET"])
def messages(request):
    entity_id = _entity(request)
    admin = has_perm(request.user, "notifications.admin", entity_id=entity_id)
    qs = OutboundMessage.objects.filter(entity_id=entity_id).select_related("recipient")
    if not (admin and request.query_params.get("all") == "1"):
        qs = qs.filter(recipient=request.user)
    me = {"channel": s.conf("channel", entity_id, request.user), "phone": s.conf("phone", entity_id, request.user),
          "provider": s.conf("provider", entity_id)}
    return Response({"admin": admin, "me": me, "results": [_row(m) for m in qs[:100]]})


@api_view(["POST"])
def test(request):
    """Sends a test message to my own number, on my chosen channel (SMS by default)."""
    entity_id = _entity(request)
    phone = s.conf("phone", entity_id, request.user)
    if not phone:
        return Response({"detail": "Renseignez d'abord votre numéro dans vos préférences."}, status=400)
    channel = s.conf("channel", entity_id, request.user)
    try:
        m = s.send(entity_id=entity_id, phone=phone, channel=channel if channel != "none" else "sms",
                   body="Omni : message de test. Vos notifications arriveront ainsi.", recipient=request.user,
                   source="test", actor=request.user)
    except ValidationError as e:
        return Response({"detail": " ".join(e.messages)}, status=400)
    return Response(_row(m), status=201)


@api_view(["POST"])
def preferences(request):
    """My own channel (P02) and number (P03), saved at the user level."""
    entity_id = _entity(request)
    channel, phone = request.data.get("channel", "none"), str(request.data.get("phone") or "").strip()
    try:
        if phone:
            phone = s.normalize(phone, entity_id)
        if channel != "none" and not phone:
            raise ValidationError("Indiquez votre numéro pour recevoir des messages.")
        st.set_setting(s.NAME, "phone", phone, actor=request.user, level="user", target_id=request.user.pk)
        st.set_setting(s.NAME, "channel", channel, actor=request.user, level="user", target_id=request.user.pk)
    except ValidationError as e:
        detail = e.message_dict if hasattr(e, "error_dict") else " ".join(e.messages)
        return Response({"detail": detail}, status=400)
    return Response({"channel": channel, "phone": phone})


urlpatterns = [
    path("notifications_sms_whatsapp/preferences", preferences),
    path("notifications_sms_whatsapp/messages", messages),
    path("notifications_sms_whatsapp/test", test),
]
