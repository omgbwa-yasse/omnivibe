import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.projects import permissions as P
from omni.api import _auth
from omni.core.permissions import PermissionDenied as OmniDenied
from omni.core.permissions import accessible_entities, has_perm

from . import services as s
from .models import Request


def _err(e: Exception) -> JsonResponse:
    if isinstance(e, (PermissionDenied, OmniDenied)):
        return JsonResponse({"message": "Accès refusé."}, status=403)
    errors = getattr(e, "message_dict", None) or {"__all__": list(getattr(e, "messages", [str(e)]))}
    return JsonResponse({"message": " ".join(m for v in errors.values() for m in v), "errors": errors}, status=422)


def _body(request) -> dict:
    try:
        return json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return {}


def _row(r: Request) -> dict:
    who = lambda u: (u.get_full_name() or u.username) if u else ""  # noqa: E731
    return {
        "id": r.pk,
        "title": r.title,
        "need": r.need,
        "requester": who(r.requester),
        "estimated_budget": str(r.estimated_budget),
        "wished_start": r.wished_start.isoformat() if r.wished_start else None,
        "wished_end": r.wished_end.isoformat() if r.wished_end else None,
        **{k: getattr(r, k) for k in s.SCORES},
        "score": r.score,
        "status": r.status,
        "status_label": r.get_status_display(),
        "decision_note": r.decision_note,
        "decided_by": who(r.decided_by),
        "project_id": str(r.project_id) if r.project_id else None,
        "created_at": r.created_at.isoformat(),
    }


@csrf_exempt
def requests_(request):
    if denied := _auth(request):
        return denied
    d = _body(request) if request.method == "POST" else {}
    try:
        eid = int(request.GET.get("entity") or d.get("entity") or 0)
    except (TypeError, ValueError):
        eid = 0
    if not accessible_entities(request.user).filter(pk=eid).exists():
        return JsonResponse({"message": "Accès refusé."}, status=403)
    if request.method == "POST":
        try:
            return JsonResponse(_row(s.submit(user=request.user, entity_id=eid, **d)), status=201)
        except (ValidationError, PermissionDenied, OmniDenied) as e:
            return _err(e)
    pmo = has_perm(request.user, P.ADD, entity_id=eid)
    qs = Request.objects.filter(entity_id=eid).select_related("requester", "decided_by")
    if not pmo:
        qs = qs.filter(requester=request.user)  # a requester sees only their own requests
    return JsonResponse({"can_decide": pmo, "data": [_row(r) for r in qs]})


@csrf_exempt
def one(request, pk, action=None):
    if denied := _auth(request):
        return denied
    r = Request.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if r is None:
        return JsonResponse({"message": "Introuvable."}, status=404)
    d = _body(request)
    try:
        if action in ("approve", "reject") and request.method == "POST":
            r = s.decide(user=request.user, request=r, approve=action == "approve", note=str(d.get("note", "")))
        elif request.method == "PATCH":
            r = s.score(user=request.user, request=r, **d)
    except (ValidationError, PermissionDenied, OmniDenied) as e:
        return _err(e)
    return JsonResponse(_row(r))


urlpatterns = [
    path("projects_intake/requests", requests_),
    path("projects_intake/requests/<int:pk>", one),
    path("projects_intake/requests/<int:pk>/<str:action>", one),
]
