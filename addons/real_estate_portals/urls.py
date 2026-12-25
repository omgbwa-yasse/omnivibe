"""API of the add-on real_estate_portals."""
from __future__ import annotations

import json

from django.core.cache import cache
from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from rest_framework.response import Response

from addons.connectors.urls import entity_of, guard

from . import services as s

RATE = 120


@guard(["GET"])
def overview(request):
    return Response(s.overview(request.user, entity_of(request)))


@guard(["POST"])
def save(request):
    return Response({"id": s.save(request.user, entity_of(request), request.data).pk})


@guard(["POST"])
def token(request, pk):
    s.new_token(request.user, entity_of(request), pk)
    return Response({"ok": True})


@guard(["POST"])
def simulate(request, pk):
    x = s.simulate(request.user, entity_of(request), pk)
    return Response({"lead": x.lead_id})


def _error(e) -> str:
    msg = getattr(e, "message_dict", None)
    return " ".join(m for v in msg.values() for m in v) if msg else "Refusé."


def feed(request, token, ext):
    try:
        _, body, ctype = s.feed(token)
    except Exception as e:
        return JsonResponse({"message": _error(e)}, status=404)
    return HttpResponse(body, content_type=f"{ctype}; charset=utf-8")


@csrf_exempt
def leads(request, token):
    if request.method != "POST":
        return JsonResponse({"message": "POST attendu."}, status=405)
    key = f"rep:{token[:12]}:{timezone.now():%Y%m%d%H%M}"
    hits = cache.get_or_set(key, 0, 70)
    if hits >= RATE:
        return JsonResponse({"message": "Trop de requêtes."}, status=429)
    cache.set(key, hits + 1, 70)
    try:
        data = json.loads(request.body or b"{}") if len(request.body) <= 64_000 else None
        if not isinstance(data, dict):
            return JsonResponse({"message": "JSON attendu."}, status=400)
        x = s.receive(s.by_token(token), data)
    except ValueError:
        return JsonResponse({"message": "JSON attendu."}, status=400)
    except Exception as e:
        text = _error(e)
        return JsonResponse({"ok": False, "message": text}, status=404 if "inconnu" in text else 400)
    return JsonResponse({"ok": True, "lead": x.lead_id})


urlpatterns = [
    path("real_estate_portals/overview", overview),
    path("real_estate_portals/portals", save),
    path("real_estate_portals/portals/<int:pk>/token", token),
    path("real_estate_portals/portals/<int:pk>/simulate", simulate),
    path("real_estate_portals/feed/<str:token>.<str:ext>", feed),
    path("real_estate_portals/leads/<str:token>", leads),
]
