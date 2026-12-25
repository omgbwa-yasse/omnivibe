import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import accessible_entities

from . import services as s
from .models import Agent

DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def _row(a: Agent) -> dict:
    last = a.runs.first()
    return {
        "id": a.pk,
        "name": a.name,
        "handle": a.handle,
        "instructions": a.instructions,
        "frequency": a.frequency,
        "frequency_label": a.get_frequency_display(),
        "hour": a.hour,
        "weekday": a.weekday,
        "weekday_label": DAYS[a.weekday],
        "is_active": a.is_active,
        "next_run_at": a.next_run_at.isoformat() if a.next_run_at else None,
        "last_run_at": a.last_run_at.isoformat() if a.last_run_at else None,
        "last": {
            "status": last.status,
            "status_label": last.get_status_display(),
            "answer": last.answer[:600],
            "conversation_id": last.conversation_id,
        }
        if last
        else None,
    }


def _body(request) -> dict:
    try:
        return json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return {}


def _err(exc: Exception) -> JsonResponse:
    if isinstance(exc, PermissionDenied):
        return JsonResponse({"message": "Accès refusé."}, status=403)
    errors = getattr(exc, "message_dict", {"__all__": [str(exc)]})
    return JsonResponse({"message": "Vérifiez le formulaire.", "errors": errors}, status=422)


@csrf_exempt
def agents(request):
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
            return JsonResponse(_row(s.save_agent(user=request.user, entity_id=eid, **d)), status=201)
        except (ValidationError, PermissionDenied) as exc:
            return _err(exc)
    # Only the person's own agents: like the memory, agents are never shared between colleagues.
    qs = Agent.objects.filter(owner=request.user, entity_id=eid).prefetch_related("runs")
    return JsonResponse({"data": [_row(a) for a in qs]})


@csrf_exempt
def agent(request, pk: int):
    if denied := _auth(request):
        return denied
    a = Agent.objects.filter(pk=pk, owner=request.user).first()
    if a is None:
        return JsonResponse({"message": "Introuvable."}, status=404)
    if request.method == "DELETE":
        a.delete()
        return JsonResponse({}, status=204)
    if request.method == "PATCH":
        try:
            return JsonResponse(_row(s.save_agent(user=request.user, entity_id=a.entity_id, agent=a, **_body(request))))
        except (ValidationError, PermissionDenied) as exc:
            return _err(exc)
    return JsonResponse(_row(a))


@csrf_exempt
def run_now(request, pk: int):
    if denied := _auth(request):
        return denied
    a = Agent.objects.filter(pk=pk, owner=request.user).first()
    if a is None or request.method != "POST":
        return JsonResponse({"message": "Introuvable."}, status=404)
    r = s.run_agent(a)
    return JsonResponse({"status": r.status, "answer": r.answer, "conversation_id": r.conversation_id})


urlpatterns = [
    path("ai_agents/agents", agents),
    path("ai_agents/agents/<int:pk>", agent),
    path("ai_agents/agents/<int:pk>/run", run_now),
]
