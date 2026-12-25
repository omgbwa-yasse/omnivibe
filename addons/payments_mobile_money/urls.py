"""API of the add-on payments_mobile_money: links for staff, public payment page, operator callbacks."""
from __future__ import annotations

import functools
import json

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view
from rest_framework.response import Response

from modules.payments.models import Payment
from omni.core.permissions import accessible_entities

from . import services as s
from .providers import PROVIDERS

RATE = 30          # public calls per IP and minute


def _req(r) -> dict:
    p = r.payment
    return {"token": str(r.token), "status": r.status, "status_label": r.get_status_display(), "message": r.message,
            "provider": r.provider, "operator": r.operator, "phone": r.phone, "expires_at": r.expires_at,
            "url": s.web_url(r), "payment": {"id": p.pk, "number": p.number, "amount": str(p.amount),
                                             "currency": p.currency, "label": p.label, "status": p.status}}


# ── Staff ───────────────────────────────────────────────────────────────────────────────────────

@api_view(["GET", "POST"])
def links(request):
    raw = request.data.get("payment") if request.method == "POST" else request.query_params.get("payment")
    payment = get_object_or_404(Payment, pk=raw, entity__in=accessible_entities(request.user))
    if request.method == "POST":
        return Response(_req(s.create_link(actor=request.user, payment=payment)), status=201)
    return Response([_req(r) for r in s.requests_for(actor=request.user, payment=payment)])


# ── Public page ─────────────────────────────────────────────────────────────────────────────────

def _ip(request) -> str:
    fwd = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return (fwd.split(",")[0].strip() if fwd else request.META.get("REMOTE_ADDR", "")) or "?"


def public(fn):
    @csrf_exempt
    @functools.wraps(fn)
    def view(request, *args, **kw):
        key = f"mm:{_ip(request)}:{timezone.now():%Y%m%d%H%M}"
        hits = cache.get_or_set(key, 0, 70)
        if hits >= RATE:
            return JsonResponse({"message": "Trop de requêtes, réessayez dans une minute."}, status=429)
        cache.set(key, hits + 1, 70)
        try:
            return fn(request, *args, **kw)
        except ValidationError as e:
            msgs = e.message_dict if hasattr(e, "error_dict") else {"message": e.messages}
            return JsonResponse({k: v for k, v in msgs.items()}, status=422)
    return view


def _body(request) -> dict:
    try:
        return json.loads(request.body or b"{}")
    except ValueError:
        return {}


def _public(r) -> dict:
    """What the customer may see: no internal ids, no staff names."""
    p = r.payment
    provider = PROVIDERS[r.provider]
    extra = {}
    for fn in s.PUBLIC_EXTRAS:
        extra.update(fn(r) or {})
    return {**extra, "status": r.status, "status_label": r.get_status_display(), "message": r.message,
            "entity": r.entity.name, "amount": str(p.amount), "currency": p.currency, "label": p.label,
            "number": p.number, "operators": list(provider.operators), "provider": provider.label,
            "demo": r.provider == "demo", "expires_at": r.expires_at.isoformat(), "phone": r.phone[-4:],
            "return_url": s.return_url(p)}


@public
def pay_view(request, token):
    r = s.by_token(token)
    if request.method == "POST":
        data = _body(request)
        r = s.start(r, phone=str(data.get("phone", "")), operator=str(data.get("operator", "")))
    elif r.status == "sent":
        r = s.refresh(r)
    return JsonResponse(_public(r), json_dumps_params={"ensure_ascii": False})


@public
def demo_view(request, token):
    if request.method != "POST":
        return JsonResponse({"message": "POST"}, status=405)
    r = s.demo_answer(s.by_token(token), bool(_body(request).get("approve")))
    return JsonResponse(_public(r), json_dumps_params={"ensure_ascii": False})


@csrf_exempt
def callback_view(request, provider):
    if provider not in PROVIDERS or request.method != "POST":
        return JsonResponse({"message": "Not found"}, status=404)
    data = _body(request)
    hint = str(data.get("referenceId") or data.get("externalId") or data.get("order_id") or data.get("id") or "")
    s.on_callback(provider, hint[:100])
    return JsonResponse({"ok": True})


urlpatterns = [
    path("payments_mobile_money/links", links),
    path("payments_mobile_money/callback/<slug:provider>", callback_view),
    path("pay/<uuid:token>", pay_view),
    path("pay/<uuid:token>/demo", demo_view),
]
