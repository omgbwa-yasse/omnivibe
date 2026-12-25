import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.maintenance.models import SparePart
from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from . import services as s

VIEW, ADMIN = "maintenance.view", "maintenance.manage_assets"


def _eid(request, perm, raw):
    try:
        eid = int(raw or 0)
    except (TypeError, ValueError):
        return None
    ok = accessible_entities(request.user).filter(pk=eid).exists() and has_perm(request.user, perm, entity_id=eid)
    return eid if ok else None


def parts(request):
    if denied := _auth(request):
        return denied
    if (eid := _eid(request, VIEW, request.GET.get("entity"))) is None:
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse({**s.board(eid), "can_manage": has_perm(request.user, ADMIN, entity_id=eid)})


def _body(request):
    try:
        return json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return None


@csrf_exempt
def link(request, pk):
    if denied := _auth(request):
        return denied
    if request.method != "POST" or (body := _body(request)) is None:
        return JsonResponse({"message": "Bad request"}, status=400)
    part = SparePart.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if part is None:
        return JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, ADMIN, entity_id=part.entity_id):
        return JsonResponse({"message": "Forbidden"}, status=403)
    try:
        s.link(part, body.get("product"))
    except ValidationError as e:
        return JsonResponse({"message": "Invalid", "errors": e.message_dict}, status=422)
    return JsonResponse({"ok": True})


@csrf_exempt
def retry(request):
    if denied := _auth(request):
        return denied
    if request.method != "POST" or (body := _body(request)) is None:
        return JsonResponse({"message": "Bad request"}, status=400)
    if (eid := _eid(request, ADMIN, body.get("entity"))) is None:
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse({"issued": s.retry(eid)})


urlpatterns = [
    path("maintenance_stock/parts", parts),
    path("maintenance_stock/parts/<str:pk>/link", link),
    path("maintenance_stock/retry", retry),
]
