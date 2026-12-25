"""Public API of the add-on payments_card (the link's token is the key), and the providers' notifications."""
from __future__ import annotations

import json

from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from addons.payments_mobile_money import services as mm
from addons.payments_mobile_money.urls import _public, public

from . import services as s
from .providers import PROVIDERS


def _body(request) -> dict:
    try:
        return json.loads(request.body or b"{}")
    except ValueError:
        return {}


@public
def card_view(request, token):
    if request.method != "POST":
        return JsonResponse({"message": "POST"}, status=405)
    s.open_checkout(mm.by_token(token))
    return JsonResponse(_public(mm.by_token(token)), json_dumps_params={"ensure_ascii": False})


@public
def demo_view(request, token):
    if request.method != "POST":
        return JsonResponse({"message": "POST"}, status=405)
    req = mm.by_token(token)
    s.demo_answer(req, bool(_body(request).get("approve")))
    return JsonResponse(_public(mm.by_token(token)), json_dumps_params={"ensure_ascii": False})


@csrf_exempt
def callback_view(request, provider):
    if provider not in PROVIDERS or request.method not in ("POST", "GET"):
        return JsonResponse({"message": "Not found"}, status=404)
    data = _body(request) if request.method == "POST" else {}
    hint = str(data.get("cpm_trans_id") or request.POST.get("cpm_trans_id") or
               ((data.get("data") or {}).get("object") or {}).get("id") or "")
    s.on_callback(provider, hint)
    return JsonResponse({"ok": True})


urlpatterns = [
    path("pay/<uuid:token>/card", card_view),
    path("pay/<uuid:token>/card/demo", demo_view),
    path("payments_card/callback/<slug:provider>", callback_view),
]
