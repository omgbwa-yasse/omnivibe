"""API of the add-on hotel_channel_manager."""
from __future__ import annotations

from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt
from rest_framework.response import Response

from addons.connectors.urls import entity_of, guard

from . import services as s


@guard(["GET"])
def overview(request):
    return Response(s.overview(request.user, entity_of(request)))


@guard(["POST"])
def mapping(request):
    s.save_mapping(request.user, entity_of(request), request.data)
    return Response({"ok": True})


@guard(["POST"])
def sync(request):
    return Response(s.run_sync(request.user, entity_of(request)))


@guard(["POST"])
def simulate(request):
    cb = s.simulate(request.user, entity_of(request), request.data)
    return Response({"status": cb.status, "error": cb.error})


@csrf_exempt
def webhook(request, entity):
    if request.method != "POST":
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        n = s.webhook(entity, request.headers.get("X-Omni-Secret", ""))
    except Exception:
        return JsonResponse({"ok": False}, status=403)
    return JsonResponse({"ok": True, "revisions": n})


urlpatterns = [
    path("hotel_channel_manager/overview", overview),
    path("hotel_channel_manager/mapping", mapping),
    path("hotel_channel_manager/sync", sync),
    path("hotel_channel_manager/simulate", simulate),
    path("hotel_channel_manager/webhook/<int:entity>", webhook),
]
