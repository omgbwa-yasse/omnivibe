import datetime as dt
import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.projects import permissions as P
from modules.projects.models import Project, ProjectTask
from omni.api import _auth
from omni.core.permissions import PermissionDenied as OmniDenied
from omni.core.permissions import accessible_entities, has_perm

from . import services as s
from .models import Dependency


def _err(e: Exception) -> JsonResponse:
    if isinstance(e, (PermissionDenied, OmniDenied)):
        return JsonResponse({"message": "Forbidden"}, status=403)
    errors = getattr(e, "message_dict", None) or {"__all__": list(getattr(e, "messages", [str(e)]))}
    return JsonResponse({"message": " ".join(m for v in errors.values() for m in v), "errors": errors}, status=422)


def _body(request) -> dict:
    return json.loads(request.body or b"{}")


def chart(request, pk):
    if denied := _auth(request):
        return denied
    p = Project.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if p is None:
        return JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, P.VIEW, entity_id=p.entity_id):
        return JsonResponse({"message": "Forbidden"}, status=403)
    data = s.chart(p)
    data["can_change"] = has_perm(request.user, P.CHANGE, entity_id=p.entity_id)
    return JsonResponse(data)


def _link(request, pk):
    return ProjectTask.objects.filter(pk=pk, project__entity__in=accessible_entities(request.user)).select_related(
        "project", "task").first()


@csrf_exempt
def schedule(request, pk: int):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    link = _link(request, pk)
    if link is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        d = _body(request)
        return JsonResponse(s.set_schedule(actor=request.user, link=link, start_on=dt.date.fromisoformat(d["start_on"]),
                                           end_on=dt.date.fromisoformat(d["end_on"]),
                                           progress=d.get("progress") if d.get("progress") not in (None, "") else None))
    except (KeyError, ValueError):
        return JsonResponse({"message": "Dates invalides."}, status=400)
    except (ValidationError, PermissionDenied, OmniDenied) as e:
        return _err(e)


@csrf_exempt
def dependencies(request):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    try:
        d = _body(request)
        pre, suc = _link(request, int(d["predecessor"])), _link(request, int(d["successor"]))
        if pre is None or suc is None:
            return JsonResponse({"message": "Not found"}, status=404)
        s.add_dependency(actor=request.user, predecessor=pre, successor=suc, lag_days=int(d.get("lag_days") or 0))
    except (KeyError, ValueError):
        return JsonResponse({"message": "Données invalides."}, status=400)
    except (ValidationError, PermissionDenied, OmniDenied) as e:
        return _err(e)
    return JsonResponse(s.chart(pre.project))


@csrf_exempt
def delete_dependency(request, pk: int):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    dep = Dependency.objects.filter(pk=pk, predecessor__project__entity__in=accessible_entities(
        request.user)).select_related("predecessor__project").first()
    if dep is None:
        return JsonResponse({"message": "Not found"}, status=404)
    project = dep.predecessor.project
    try:
        s.remove_dependency(actor=request.user, dep=dep)
    except (PermissionDenied, OmniDenied) as e:
        return _err(e)
    return JsonResponse(s.chart(project))


urlpatterns = [path("projects_gantt/projects/<str:pk>", chart),
               path("projects_gantt/links/<int:pk>/schedule", schedule),
               path("projects_gantt/dependencies", dependencies),
               path("projects_gantt/dependencies/<int:pk>/delete", delete_dependency)]
