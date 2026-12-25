import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.hr import permissions as HP
from omni.api import _auth
from omni.core.permissions import PermissionDenied as OmniDenied
from omni.core.permissions import accessible_entities, has_perm

from . import services as s
from .models import ChangeRequest


def _eid(request, data=None) -> int:
    try:
        eid = int((data or {}).get("entity") or request.GET.get("entity") or 0)
    except (TypeError, ValueError):
        return 0
    return eid if accessible_entities(request.user).filter(pk=eid).exists() else 0


def _err(e: Exception) -> JsonResponse:
    if isinstance(e, (PermissionDenied, OmniDenied)):
        return JsonResponse({"message": str(e) or "Forbidden"}, status=403)
    errors = getattr(e, "message_dict", None) or {"__all__": list(getattr(e, "messages", [str(e)]))}
    return JsonResponse({"message": " ".join(m for v in errors.values() for m in v), "errors": errors}, status=422)


def me(request):
    if denied := _auth(request):
        return denied
    eid = _eid(request)
    if not eid:
        return JsonResponse({"message": "Forbidden"}, status=403)
    try:
        return JsonResponse(s.file_of(s.me(request.user, eid)))
    except (PermissionDenied, OmniDenied):
        return JsonResponse({"employee": None})


@csrf_exempt
def requests_(request):
    if denied := _auth(request):
        return denied
    try:
        if request.method == "POST":
            data = json.loads(request.body or b"{}")
            eid = _eid(request, data)
            if not eid:
                return JsonResponse({"message": "Forbidden"}, status=403)
            r = s.ask(user=request.user, entity_id=eid, field=str(data.get("field", "")),
                      value=str(data.get("value", "")), note=str(data.get("note", "")))
            return JsonResponse(s.row(r), status=201)
    except ValueError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    except (ValidationError, PermissionDenied, OmniDenied) as e:
        return _err(e)
    eid = _eid(request)
    if not eid or not has_perm(request.user, HP.CHANGE, entity_id=eid):
        return JsonResponse({"message": "Forbidden"}, status=403)
    reveal = has_perm(request.user, HP.VIEW_SENSITIVE, entity_id=eid)
    qs = ChangeRequest.objects.filter(entity_id=eid).select_related("employee")
    state = request.GET.get("state", "pending")
    if state != "all":
        qs = qs.filter(state=state)
    return JsonResponse({"items": [s.row(r, reveal=reveal) for r in qs[:200]],
                         "pending": ChangeRequest.objects.filter(entity_id=eid, state="pending").count()})


@csrf_exempt
def decide(request, pk: int):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    r = ChangeRequest.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).select_related(
        "employee").first()
    if r is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        data = json.loads(request.body or b"{}")
        if data.get("decision") == "cancel":
            return JsonResponse(s.row(s.cancel(user=request.user, request=r)))
        return JsonResponse(s.row(s.decide(actor=request.user, request=r, approve=data.get("decision") == "approve",
                                           reason=str(data.get("reason", "")))))
    except ValueError:
        return JsonResponse({"message": "Invalid JSON"}, status=400)
    except (ValidationError, PermissionDenied, OmniDenied) as e:
        return _err(e)


urlpatterns = [path("hr_self_service/me", me), path("hr_self_service/requests", requests_),
               path("hr_self_service/requests/<int:pk>/decide", decide)]
