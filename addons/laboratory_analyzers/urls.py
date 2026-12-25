"""API of the add-on laboratory_analyzers."""
from __future__ import annotations

from django.core.cache import cache
from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from rest_framework.response import Response

from addons.connectors.urls import entity_of, guard

from . import parsers
from . import services as s

RATE = 600   # messages a minute per analyser


@guard(["GET"])
def overview(request):
    return Response(s.overview(request.user, entity_of(request)))


@guard(["POST"])
def save(request):
    a = s.save(request.user, entity_of(request), request.data)
    return Response({"id": a.pk})


@guard(["POST"])
def token(request, pk):
    s.new_token(request.user, entity_of(request), pk)
    return Response({"ok": True})


@guard(["POST"])
def paste(request, pk):
    m = s.paste(request.user, entity_of(request), pk, str(request.data.get("message", "")))
    return Response({"status": m.status, "filled": m.filled, "problems": m.problems})


@guard(["POST"])
def demo(request, pk):
    m = s.demo(request.user, entity_of(request), pk)
    return Response({"status": m.status, "filled": m.filled, "problems": m.problems})


@csrf_exempt
def inbox(request, pk):
    """The analyser's middleware posts the raw message; `Authorization: Bearer <token>` or `?token=`."""
    if request.method != "POST":
        return JsonResponse({"message": "POST attendu."}, status=405)
    key = f"lab:{pk}:{timezone.now():%Y%m%d%H%M}"
    hits = cache.get_or_set(key, 0, 70)
    if hits >= RATE:
        return JsonResponse({"message": "Trop de messages."}, status=429)
    cache.set(key, hits + 1, 70)
    auth = request.headers.get("Authorization", "")
    tok = auth[7:] if auth.lower().startswith("bearer ") else request.GET.get("token", "")
    try:
        a = s.by_token(pk, tok)
        m, header = s.ingest(a, request.body.decode("utf-8", "replace"), channel="http")
    except Exception as e:
        msg = getattr(e, "message_dict", None)
        text = " ".join(x for v in msg.values() for x in v) if msg else "Refusé."
        return JsonResponse({"ok": False, "message": text}, status=404 if "inconnu" in text else 400)
    if a.protocol == "hl7":
        return HttpResponse(parsers.ack(header, m.status != "error", "; ".join(m.problems)),
                            content_type="application/hl7-v2; charset=utf-8")
    return JsonResponse({"ok": m.status != "error", "filled": m.filled, "problems": m.problems})


urlpatterns = [
    path("laboratory_analyzers/overview", overview),
    path("laboratory_analyzers/analyzers", save),
    path("laboratory_analyzers/analyzers/<int:pk>/token", token),
    path("laboratory_analyzers/analyzers/<int:pk>/paste", paste),
    path("laboratory_analyzers/analyzers/<int:pk>/demo", demo),
    path("laboratory_analyzers/inbox/<int:pk>", inbox),
]
