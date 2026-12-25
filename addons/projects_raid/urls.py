import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.projects import permissions as P
from modules.projects.models import Project
from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from . import services as s
from .models import Item


def _err(e: Exception) -> JsonResponse:
    if isinstance(e, PermissionDenied):
        return JsonResponse({"message": "Accès refusé."}, status=403)
    errors = getattr(e, "message_dict", {"__all__": [str(e)]})
    return JsonResponse({"message": "Vérifiez le formulaire.", "errors": errors}, status=422)


def _project(request, pk):
    p = Project.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if p is None or not has_perm(request.user, P.VIEW, entity_id=p.entity_id):
        return None
    return p


def row(i: Item, limit: int) -> dict:
    return {
        "id": i.pk,
        "kind": i.kind,
        "kind_label": i.get_kind_display(),
        "title": i.title,
        "description": i.description,
        "probability": i.probability,
        "impact": i.impact,
        "score": i.score,
        "critical": i.score >= limit,
        "owner_id": i.owner_id,
        "owner": (i.owner.get_full_name() or i.owner.username) if i.owner else "",
        "response": i.response,
        "due_date": i.due_date.isoformat() if i.due_date else None,
        "status": i.status,
        "status_label": i.get_status_display(),
    }


def _body(request) -> dict:
    try:
        return json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return {}


@csrf_exempt
def items(request, pk):
    if denied := _auth(request):
        return denied
    p = _project(request, pk)
    if p is None:
        return JsonResponse({"message": "Introuvable."}, status=404)
    if request.method == "POST":
        try:
            return JsonResponse(
                row(s.save(user=request.user, project=p, **_body(request)), s.critical(p.entity_id)), status=201
            )
        except (ValidationError, PermissionDenied) as e:
            return _err(e)
    limit = s.critical(p.entity_id)
    qs = p.raid_items.select_related("owner")
    people = [
        {"id": m.user_id, "name": m.user.get_full_name() or m.user.username} for m in p.members.select_related("user")
    ]
    return JsonResponse(
        {
            "project": {"id": str(p.pk), "code": p.code, "name": p.name},
            "critical_score": limit,
            "can_edit": s.can_edit(request.user, p),
            "people": people,
            "exposure": s.exposure(p),
            "data": [row(i, limit) for i in qs],
        }
    )


@csrf_exempt
def item(request, pk):
    if denied := _auth(request):
        return denied
    i = Item.objects.filter(pk=pk).select_related("project").first()
    if i is None or _project(request, i.project_id) is None:
        return JsonResponse({"message": "Introuvable."}, status=404)
    try:
        if request.method == "DELETE":
            if not s.can_edit(request.user, i.project):
                raise PermissionDenied
            i.delete()
            return JsonResponse({}, status=204)
        if request.method == "PATCH":
            return JsonResponse(
                row(
                    s.save(user=request.user, project=i.project, item=i, **_body(request)),
                    s.critical(i.project.entity_id),
                )
            )
    except (ValidationError, PermissionDenied) as e:
        return _err(e)
    return JsonResponse(row(i, s.critical(i.project.entity_id)))


urlpatterns = [
    path("projects_raid/projects/<uuid:pk>/items", items),
    path("projects_raid/items/<int:pk>", item),
]
