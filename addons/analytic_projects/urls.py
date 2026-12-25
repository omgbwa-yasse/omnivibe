import json

from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from . import services as s


def _eid(request, perm, raw):
    try:
        eid = int(raw or 0)
    except (TypeError, ValueError):
        return None
    ok = accessible_entities(request.user).filter(pk=eid).exists() and has_perm(request.user, perm, entity_id=eid)
    return eid if ok else None


def projects(request):
    if denied := _auth(request):
        return denied
    if (eid := _eid(request, "analytic.view_analytic", request.GET.get("entity"))) is None:
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse({"items": s.board(eid), "can_sync": has_perm(request.user, "analytic.admin", entity_id=eid)})


@csrf_exempt
def sync(request):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    try:
        body = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    if (eid := _eid(request, "analytic.admin", body.get("entity"))) is None:
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse({"sections": s.sync(eid)})


urlpatterns = [path("analytic_projects/projects", projects), path("analytic_projects/sync", sync)]
