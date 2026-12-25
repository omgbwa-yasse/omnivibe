from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.archives import permissions as P
from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from . import services as s


def _entity(request, perm):
    try:
        eid = int(request.GET.get("entity") or request.POST.get("entity") or 0)
    except ValueError:
        eid = 0
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(request.user, perm, entity_id=eid):
        return None
    return eid


def search(request):
    if denied := _auth(request):
        return denied
    if (eid := _entity(request, P.VIEW)) is None:
        return JsonResponse({"message": "Forbidden"}, status=403)
    q = " ".join((request.GET.get("q") or "").split())[:200]
    return JsonResponse(
        {"query": q, "items": s.search(request.user, q, limit=50, entity_id=eid), "stats": s.stats(eid)}
    )


def stats(request):
    if denied := _auth(request):
        return denied
    if (eid := _entity(request, P.VIEW)) is None:
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse(s.stats(eid) | {"can_reindex": has_perm(request.user, P.MANAGE_PLAN, entity_id=eid)})


@csrf_exempt
def reindex(request):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    import json

    try:
        eid = int(json.loads(request.body or b"{}").get("entity") or 0)
    except (ValueError, TypeError, json.JSONDecodeError):
        return JsonResponse({"message": "Invalid entity"}, status=400)
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(
        request.user, P.MANAGE_PLAN, entity_id=eid
    ):
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse({"indexed": s.reindex(eid), **s.stats(eid)})


urlpatterns = [
    path("archives_fulltext/search", search),
    path("archives_fulltext/stats", stats),
    path("archives_fulltext/reindex", reindex),
]
