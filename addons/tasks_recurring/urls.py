import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from . import services as s
from .models import Rule

VIEW, CHANGE = "tasks.view_task", "tasks.change_task"


def _eid(request, perm: str, raw) -> int | None:
    try:
        eid = int(raw or 0)
    except (TypeError, ValueError):
        return None
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(request.user, perm, entity_id=eid):
        return None
    return eid


def _body(request) -> dict | None:
    try:
        return json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return None


@csrf_exempt
def rules(request):
    if denied := _auth(request):
        return denied
    if request.method == "GET":
        if (eid := _eid(request, VIEW, request.GET.get("entity"))) is None:
            return JsonResponse({"message": "Forbidden"}, status=403)
        return JsonResponse({"items": s.rows(eid), "can_manage": has_perm(request.user, CHANGE, entity_id=eid)})
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    if (body := _body(request)) is None:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    if (eid := _eid(request, CHANGE, body.get("entity"))) is None:
        return JsonResponse({"message": "Forbidden"}, status=403)
    try:
        rule = s.save_rule(entity_id=eid, actor=request.user, data=body)
    except ValidationError as e:
        return JsonResponse({"message": "Invalid", "errors": e.message_dict}, status=422)
    return JsonResponse({"id": rule.pk}, status=201)


@csrf_exempt
def toggle(request, pk):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    rule = Rule.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if rule is None:
        return JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, CHANGE, entity_id=rule.entity_id):
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse({"active": s.toggle(rule, request.user).active})


@csrf_exempt
def run(request):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    if (body := _body(request)) is None:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    if (eid := _eid(request, CHANGE, body.get("entity"))) is None:
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse({"created": s.run(eid, actor=request.user)})


urlpatterns = [
    path("tasks_recurring/rules", rules),
    path("tasks_recurring/rules/<int:pk>/toggle", toggle),
    path("tasks_recurring/run", run),
]
