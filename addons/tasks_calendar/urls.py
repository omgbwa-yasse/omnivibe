import json

from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from . import services as s


@csrf_exempt
def sync(request):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    try:
        eid = int(json.loads(request.body or b"{}").get("entity") or 0)
    except (ValueError, json.JSONDecodeError):
        return JsonResponse({"message": "Bad request"}, status=400)
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(
        request.user, "tasks.change_task", entity_id=eid
    ):
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse({"events": s.sync(eid)})


urlpatterns = [path("tasks_calendar/sync", sync)]
