"""API of the add-on workflows_connectors."""
from __future__ import annotations

from django.core.cache import cache
from django.http import JsonResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from rest_framework.response import Response

from addons.connectors.urls import entity_of, guard

from . import services as s

RATE = 60      # inbound calls per hook and minute


@guard(["GET"])
def overview(request):
    return Response(s.overview(request.user, entity_of(request)))


@guard(["POST"])
def hook(request):
    s.save_hook(request.user, entity_of(request), request.data)
    return Response({"ok": True})


@guard(["POST"])
def hook_delete(request, pk):
    s.delete_hook(request.user, entity_of(request), pk)
    return Response({"ok": True})


@guard(["POST"])
def action(request):
    s.save_action(request.user, entity_of(request), request.data, request.data.get("id"))
    return Response({"ok": True})


@guard(["POST"])
def action_delete(request, pk):
    s.delete_action(request.user, entity_of(request), pk)
    return Response({"ok": True})


@guard(["POST"])
def action_test(request, pk):
    run = s.test_action(request.user, entity_of(request), pk)
    if run.status in ("failed", "pending") and run.error:
        return Response({"message": f"Échec de l'envoi : {run.error}", "status": run.status}, status=400)
    return Response({"status": run.status, "body": run.body})


@csrf_exempt
def inbound(request, token):
    if request.method != "POST":
        return JsonResponse({"message": "POST attendu."}, status=405)
    key = f"wfc:{token}:{timezone.now():%Y%m%d%H%M}"
    hits = cache.get_or_set(key, 0, 70)
    if hits >= RATE:
        return JsonResponse({"message": "Trop de requêtes."}, status=429)
    cache.set(key, hits + 1, 70)
    try:
        return JsonResponse(s.receive(token, request.body, request.headers.get("X-Omni-Signature", "")))
    except Exception as e:
        msg = getattr(e, "message_dict", None)
        text = " ".join(m for v in msg.values() for m in v) if msg else "Refusé."
        return JsonResponse({"ok": False, "message": text}, status=404 if "inconnue" in text else 400)


urlpatterns = [
    path("workflows_connectors/overview", overview),
    path("workflows_connectors/hooks", hook),
    path("workflows_connectors/hooks/<int:pk>/delete", hook_delete),
    path("workflows_connectors/actions", action),
    path("workflows_connectors/actions/<int:pk>/delete", action_delete),
    path("workflows_connectors/actions/<int:pk>/test", action_test),
    path("workflows_connectors/in/<uuid:token>", inbound),
]
