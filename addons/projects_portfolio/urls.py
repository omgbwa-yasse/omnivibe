import json

from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.projects import permissions as P
from modules.projects.models import Project
from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from . import services as s
from .models import Portfolio


def _eid(request, raw, perm=P.VIEW):
    try:
        eid = int(raw or 0)
    except (TypeError, ValueError):
        return None
    ok = accessible_entities(request.user).filter(pk=eid).exists() and has_perm(request.user, perm, entity_id=eid)
    return eid if ok else None


def _body(request) -> dict:
    try:
        return json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return {}


def _row(f: Portfolio) -> dict:
    return {
        "id": f.pk,
        "kind": f.kind,
        "kind_label": f.get_kind_display(),
        "name": f.name,
        "objective": f.objective,
        "owner_id": f.owner_id,
        "project_ids": [str(p.pk) for p in f.projects.all()],
    }


def _apply(f: Portfolio, d: dict) -> JsonResponse | None:
    name = str(d.get("name", f.name or "")).strip()
    if not name:
        return JsonResponse({"message": "Vérifiez le formulaire.", "errors": {"name": ["Donnez un nom."]}}, status=422)
    f.name, f.objective = name[:120], str(d.get("objective", f.objective or ""))
    if d.get("kind") in Portfolio.Kind.values:
        f.kind = d["kind"]
    f.save()
    if "project_ids" in d:
        f.projects.set(Project.objects.filter(entity_id=f.entity_id, pk__in=[str(x) for x in d["project_ids"] or []]))
    return None


@csrf_exempt
def portfolios(request):
    if denied := _auth(request):
        return denied
    d = _body(request) if request.method == "POST" else {}
    eid = _eid(request, request.GET.get("entity") or d.get("entity"), P.CHANGE if request.method == "POST" else P.VIEW)
    if eid is None:
        return JsonResponse({"message": "Accès refusé."}, status=403)
    if request.method == "POST":
        f = Portfolio(entity_id=eid, owner=request.user)
        return _apply(f, d) or JsonResponse(_row(f), status=201)
    return JsonResponse(
        {"data": [_row(f) for f in Portfolio.objects.filter(entity_id=eid).prefetch_related("projects")]}
    )


@csrf_exempt
def portfolio(request, pk):
    if denied := _auth(request):
        return denied
    f = Portfolio.objects.filter(pk=pk).first()
    if f is None or _eid(request, f.entity_id, P.CHANGE) is None:
        return JsonResponse({"message": "Introuvable."}, status=404)
    if request.method == "DELETE":
        f.delete()
        return JsonResponse({}, status=204)
    if request.method == "PATCH":
        return _apply(f, _body(request)) or JsonResponse(_row(f))
    return JsonResponse(_row(f))


def dashboard(request):
    if denied := _auth(request):
        return denied
    eid = _eid(request, request.GET.get("entity"))
    if eid is None:
        return JsonResponse({"message": "Accès refusé."}, status=403)
    qs = Project.objects.filter(entity_id=eid, status__in=["draft", "active", "on_hold"]).select_related("manager")
    pf = request.GET.get("portfolio")
    current = None
    if pf:
        current = Portfolio.objects.filter(pk=pf, entity_id=eid).first()
        qs = qs.filter(portfolios=current) if current else qs.none()
    data = s.dashboard(list(qs.prefetch_related("milestones")), eid)
    data["portfolios"] = [
        {"id": f.pk, "name": f.name, "kind_label": f.get_kind_display()}
        for f in Portfolio.objects.filter(entity_id=eid)
    ]
    data["portfolio"] = _row(current) if current else None
    data["can_manage"] = has_perm(request.user, P.CHANGE, entity_id=eid)
    data["all_projects"] = (
        [
            {"id": str(p.pk), "label": str(p)}
            for p in Project.objects.filter(entity_id=eid).exclude(status__in=["closed", "cancelled"])
        ]
        if data["can_manage"]
        else []
    )
    return JsonResponse(data)


urlpatterns = [
    path("projects_portfolio/portfolios", portfolios),
    path("projects_portfolio/portfolios/<int:pk>", portfolio),
    path("projects_portfolio/dashboard", dashboard),
]
