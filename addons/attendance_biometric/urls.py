"""API of the add-on attendance_biometric. The terminals' paths (/iclock/…) must be forwarded by the reverse
proxy to /api/v1/attendance_biometric/iclock/… (see the README)."""
from __future__ import annotations

from django.core.cache import cache
from django.http import HttpResponse, JsonResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from rest_framework.response import Response

from addons.connectors.urls import entity_of, guard

from . import services as s

RATE = 600


@guard(["GET"])
def overview(request):
    return Response(s.overview(request.user, entity_of(request)))


@guard(["POST"])
def device(request):
    return Response({"id": s.save_device(request.user, entity_of(request), request.data).pk})


@guard(["POST"])
def badge(request):
    s.link_badge(request.user, entity_of(request), request.data)
    return Response({"ok": True})


@guard(["POST"])
def upload(request, pk):
    return Response(s.import_file(request.user, entity_of(request), pk, request.FILES.get("file")))


@guard(["POST"])
def simulate(request, pk):
    x = s.simulate(request.user, entity_of(request), pk, request.data.get("pin", ""))
    return Response({"status": x.status, "detail": x.detail})


def _limited(key: str) -> bool:
    k = f"att:{key[:20]}:{timezone.now():%Y%m%d%H%M}"
    hits = cache.get_or_set(k, 0, 70)
    cache.set(k, hits + 1, 70)
    return hits >= RATE


def _text(body: str, status: int = 200) -> HttpResponse:
    return HttpResponse(body, content_type="text/plain; charset=utf-8", status=status)


@csrf_exempt
def iclock_cdata(request):
    sn = request.GET.get("SN", "")
    if _limited(sn):
        return _text("ERROR: busy", 429)
    try:
        d = s.zk_device(sn)
        if request.method == "GET":
            return _text(s.zk_options(d))
        return _text(s.zk_push(d, request.GET.get("table", ""), request.body.decode("utf-8", "replace")))
    except s.ValidationError:
        return _text("ERROR: unknown device", 404)


@csrf_exempt
def iclock_ok(request):
    try:
        s.zk_device(request.GET.get("SN", ""))
    except s.ValidationError:
        return _text("ERROR: unknown device", 404)
    return _text("OK")


@csrf_exempt
def hikvision(request, token):
    if request.method != "POST":
        return JsonResponse({"message": "POST attendu."}, status=405)
    if _limited(token):
        return JsonResponse({"message": "Trop de requêtes."}, status=429)
    payload = request.POST.get("event_log") or request.POST.get("AccessControllerEvent") or \
        request.body.decode("utf-8", "replace")
    if request.content_type.startswith("multipart/") and not request.POST:
        payload = "{}"
    try:
        return JsonResponse(s.hik_event(s.hik_device(token), payload))
    except s.ValidationError as e:
        text = " ".join(m for v in e.message_dict.values() for m in v)
        return JsonResponse({"message": text}, status=404 if "inconnue" in text else 400)


urlpatterns = [
    path("attendance_biometric/overview", overview),
    path("attendance_biometric/devices", device),
    path("attendance_biometric/badges", badge),
    path("attendance_biometric/devices/<int:pk>/import", upload),
    path("attendance_biometric/devices/<int:pk>/simulate", simulate),
    path("attendance_biometric/iclock/cdata", iclock_cdata),
    path("attendance_biometric/iclock/getrequest", iclock_ok),
    path("attendance_biometric/iclock/devicecmd", iclock_ok),
    path("attendance_biometric/hikvision/<str:token>", hikvision),
]
