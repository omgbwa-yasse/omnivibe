import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import PermissionDenied

from . import services as s
from .models import Schedule

KEYS = ("name", "module", "resource", "params", "fmt", "frequency", "hour", "recipients", "is_active")


def _err(e):
    if isinstance(e, PermissionDenied):
        return JsonResponse({"message": "Action non autorisée."}, status=403)
    return JsonResponse(
        {
            "message": "Corrigez les champs signalés.",
            "errors": e.message_dict if hasattr(e, "error_dict") else {"__all__": e.messages},
        },
        status=422,
    )


def _data(request) -> dict:
    d = json.loads(request.body or b"{}")
    out = {k: d[k] for k in KEYS if k in d}
    if "params" not in out and d.get("query"):  # from a form: the query string of /statistics
        from urllib.parse import parse_qsl

        out["params"] = {
            k: v
            for k, v in parse_qsl(str(d["query"]))
            if k not in ("entity", "format", "rows", "limit", "module", "res") and v
        }
    if isinstance(out.get("is_active"), str):
        out["is_active"] = out["is_active"] in ("1", "true", "on")
    return out


@csrf_exempt
def schedules(request):
    if denied := _auth(request):
        return denied
    if request.method == "POST":
        d = _data(request)
        try:
            eid = int(json.loads(request.body or b"{}").get("entity") or 0)
            return JsonResponse(s.row(s.save(user=request.user, entity_id=eid, **d)), status=201)
        except (ValidationError, PermissionDenied) as e:
            return _err(e)
    qs = Schedule.objects.filter(owner=request.user)
    if request.GET.get("entity"):
        qs = qs.filter(entity_id=request.GET["entity"])
    return JsonResponse({"data": [s.row(x) for x in qs]})


@csrf_exempt
def schedule(request, pk: int):
    if denied := _auth(request):
        return denied
    x = Schedule.objects.filter(pk=pk, owner=request.user).first()
    if x is None:
        return JsonResponse({"message": "Introuvable."}, status=404)
    if request.method == "DELETE":
        x.delete()
        return JsonResponse({}, status=204)
    try:
        x = s.save(user=request.user, entity_id=x.entity_id, schedule=x, **_data(request))
    except (ValidationError, PermissionDenied) as e:
        return _err(e)
    return JsonResponse(s.row(x))


@csrf_exempt
def send_now(request, pk: int):
    if denied := _auth(request):
        return denied
    x = Schedule.objects.filter(pk=pk, owner=request.user).first()
    if x is None:
        return JsonResponse({"message": "Introuvable."}, status=404)
    s.send(x)
    x.refresh_from_db()
    return JsonResponse(s.row(x))


@csrf_exempt
def remove(request, pk: int):
    if denied := _auth(request):
        return denied
    Schedule.objects.filter(pk=pk, owner=request.user).delete()
    return JsonResponse({"ok": True})


@csrf_exempt
def toggle(request, pk: int):
    if denied := _auth(request):
        return denied
    x = Schedule.objects.filter(pk=pk, owner=request.user).first()
    if x is None:
        return JsonResponse({"message": "Introuvable."}, status=404)
    try:
        x = s.save(user=request.user, entity_id=x.entity_id, schedule=x, is_active=not x.is_active)
    except (ValidationError, PermissionDenied) as e:
        return _err(e)
    return JsonResponse(s.row(x))


urlpatterns = [
    path("statistics_schedule/schedules", schedules),
    path("statistics_schedule/schedules/<int:pk>", schedule),
    path("statistics_schedule/schedules/<int:pk>/send", send_now),
    path("statistics_schedule/schedules/<int:pk>/delete", remove),
    path("statistics_schedule/schedules/<int:pk>/toggle", toggle),
]
