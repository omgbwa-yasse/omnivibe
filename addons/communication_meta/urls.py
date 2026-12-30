"""API of the add-on: the public Meta webhook, the connected accounts (secrets write-only), the connector state of a
conversation (24-hour window, templates, delivery statuses) and the sending of a template."""
from __future__ import annotations

import json

from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.core.permissions import accessible_entities, has_perm

from . import oauth
from . import services as s
from .models import MetaAccount

MAX_BODY = 1024 * 1024


def _auth(request):
    from omni.api import _auth as auth

    return auth(request)


def _body(request) -> dict:
    try:
        return json.loads(request.body or b"{}")
    except ValueError:
        raise ValidationError({"body": ["JSON invalide."]}) from None


def _err(e: ValidationError) -> JsonResponse:
    errors = e.message_dict if hasattr(e, "error_dict") else {"__all__": e.messages}
    return JsonResponse({"message": " ".join(m for v in errors.values() for m in v), "errors": errors}, status=422)


def _entity(request, perm: str, entity_id=None):
    if denied := _auth(request):
        return None, denied
    try:
        eid = int(entity_id or request.GET.get("entity") or 0)
    except (TypeError, ValueError):
        eid = 0
    if not eid or not accessible_entities(request.user).filter(pk=eid).exists() \
            or not has_perm(request.user, perm, entity_id=eid):
        return None, JsonResponse({"message": "Forbidden"}, status=403)
    return eid, None


def webhook_url(acc: MetaAccount) -> str:
    return f"{s.public_host()}/api/v1/communication_meta/webhook" + ("" if acc.via_app else f"/{acc.key}")


def _row(acc: MetaAccount) -> dict:
    return {"id": acc.pk, "kind": acc.kind, "kind_label": str(acc.get_kind_display()), "name": acc.name,
            "provider": acc.provider, "phone_number_id": acc.phone_number_id, "waba_id": acc.waba_id,
            "display_phone": acc.display_phone, "page_id": acc.page_id, "instagram_id": acc.instagram_id,
            "channel": acc.channel.name, "channel_id": acc.channel_id,
            "instagram_channel": acc.instagram_channel.name if acc.instagram_channel_id else "",
            "has_token": acc.has_secret("access_token"), "has_app_secret": acc.has_secret("app_secret"),
            "webhook_url": webhook_url(acc), "verify_token": acc.verify_token,
            "verified_at": acc.verified_at, "last_event_at": acc.last_event_at, "tested_at": acc.tested_at,
            "test_ok": acc.test_ok, "test_error": acc.test_error, "templates_synced_at": acc.templates_synced_at,
            "templates": acc.templates.count(), "approved_templates": acc.templates.filter(status="APPROVED").count(),
            "is_active": acc.is_active, "via_app": acc.via_app}


@csrf_exempt
def app_webhook(request):
    """Public endpoint of the Omni application: every page connected in one click (oauth.py)."""
    if request.method == "GET":
        challenge = oauth.verify(request.GET.get("hub.mode", ""), request.GET.get("hub.verify_token", ""),
                                 request.GET.get("hub.challenge", ""))
        return HttpResponse(challenge, content_type="text/plain") if challenge is not None \
            else JsonResponse({"message": "Forbidden"}, status=403)
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    raw = request.body
    if len(raw) > MAX_BODY:
        return JsonResponse({"message": "Too large"}, status=413)
    if not oauth.check_signature(raw, request.headers.get("X-Hub-Signature-256", "")):
        return JsonResponse({"message": "Bad signature"}, status=403)
    try:
        ok = oauth.dispatch(json.loads(raw or b"{}"))
    except ValueError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    return JsonResponse({"ok": ok}, status=200 if ok else 500)


@csrf_exempt
def webhook(request, key: str):
    """Public endpoint declared in the Meta app: GET = subscription check, POST = signed events."""
    try:
        acc = MetaAccount.objects.get(key=key, is_active=True)
    except ObjectDoesNotExist:
        return JsonResponse({"message": "Unknown account"}, status=404)
    if request.method == "GET":
        challenge = s.verify(acc, request.GET.get("hub.mode", ""), request.GET.get("hub.verify_token", ""),
                             request.GET.get("hub.challenge", ""))
        return HttpResponse(challenge, content_type="text/plain") if challenge is not None \
            else JsonResponse({"message": "Forbidden"}, status=403)
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    raw = request.body
    if len(raw) > MAX_BODY:
        return JsonResponse({"message": "Too large"}, status=413)
    if not s.check_signature(acc, raw, request.headers.get("X-Hub-Signature-256", "")):
        return JsonResponse({"message": "Bad signature"}, status=403)
    try:
        counts = s.handle(acc, json.loads(raw or b"{}"))
    except ValueError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    return JsonResponse({"ok": True, **counts})


@csrf_exempt
def accounts(request):
    if request.method == "GET":
        eid, denied = _entity(request, "communication.admin")
        if denied:
            return denied
        rows = MetaAccount.objects.filter(entity_id=eid).select_related("channel", "instagram_channel")
        return JsonResponse({"items": [_row(a) for a in rows]})
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    try:
        data = _body(request)
        eid, denied = _entity(request, "communication.admin", data.get("entity"))
        if denied:
            return denied
        return JsonResponse(_row(s.save_account(entity_id=eid, data=data)), status=201)
    except ValidationError as e:
        return _err(e)


def _account(request, pk: int):
    if denied := _auth(request):
        return None, denied
    acc = MetaAccount.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if acc is None:
        return None, JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, "communication.admin", entity_id=acc.entity_id):
        return None, JsonResponse({"message": "Forbidden"}, status=403)
    return acc, None


@csrf_exempt
def account(request, pk: int, op: str = ""):
    acc, denied = _account(request, pk)
    if denied:
        return denied
    try:
        if not op and request.method == "GET":
            return JsonResponse(_row(acc))
        if not op and request.method in ("PATCH", "POST"):
            return JsonResponse(_row(s.save_account(entity_id=acc.entity_id, data=_body(request), account=acc)))
        if request.method != "POST":
            return JsonResponse({"message": "Method not allowed"}, status=405)
        if op == "test":
            return JsonResponse(_row(s.test_connection(acc)))
        if op == "sync":
            n = s.sync_templates(acc)
            return JsonResponse({**_row(acc), "synced": n})
        if op == "simulate":
            data = _body(request)
            return JsonResponse(s.simulate(acc, text=str(data.get("text", ""))[:2000],
                                           sender=str(data.get("from", ""))[:40], name=str(data.get("name", ""))[:150],
                                           platform=str(data.get("platform", "")), statuses=bool(data.get("statuses"))))
    except ValidationError as e:
        return _err(e)
    return JsonResponse({"message": "Unknown action"}, status=404)


def _conversation(request, pk: int, perm: str):
    from modules.communication.models import Conversation

    if denied := _auth(request):
        return None, denied
    conv = Conversation.objects.filter(pk=pk, entity__in=accessible_entities(request.user)) \
        .select_related("channel").first()
    if conv is None:
        return None, JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, f"communication.{perm}", entity_id=conv.entity_id):
        return None, JsonResponse({"message": "Forbidden"}, status=403)
    return conv, None


def conversation(request, pk: int):
    conv, denied = _conversation(request, pk, "view_conversation")
    return denied or JsonResponse(s.conversation_info(conv))


@csrf_exempt
def conversation_template(request, pk: int):
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    conv, denied = _conversation(request, pk, "reply_conversation")
    if denied:
        return denied
    try:
        data = _body(request)
        params = data.get("params") or []
        if isinstance(params, str):
            params = [p for p in params.split("\n")]
        msg = s.send_template(conv, request.user, template=str(data.get("template", "")), params=list(params))
    except ValidationError as e:
        return _err(e)
    return JsonResponse({"id": msg.pk, "delivery": msg.delivery, "error": msg.error})


urlpatterns = [
    path("communication_meta/webhook", app_webhook),
    path("communication_meta/webhook/<str:key>", webhook),
    path("communication_meta/accounts", accounts),
    path("communication_meta/accounts/<int:pk>", account),
    path("communication_meta/accounts/<int:pk>/<str:op>", account),
    path("communication_meta/conversations/<int:pk>", conversation),
    path("communication_meta/conversations/<int:pk>/template", conversation_template),
]
