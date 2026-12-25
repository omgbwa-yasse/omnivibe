"""Routes of the add-on: documents of a space ready to be filed, and filing in a heading of module 14."""

import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from modules.workplaces.models import Workplace
from omni.core.permissions import PermissionDenied, accessible_entities
from omni.vertical import _error

from . import services


def _space(request, pk):
    ids = accessible_entities(request.user).values_list("id", flat=True)
    return Workplace.objects.filter(pk=pk, entity_id__in=ids).first()


@csrf_exempt
def candidates_view(request, pk: int):
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    space = _space(request, pk)
    if space is None:
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        services._need_admin(space, request.user)
    except PermissionDenied as e:
        return _error(e)
    rows = [{"id": d.pk, "name": d.name, "version": d.version, "size": d.size} for d in services.candidates(space)]
    return JsonResponse({"documents": rows})


@csrf_exempt
def file_view(request, pk: int):
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    space = _space(request, pk)
    if space is None:
        return JsonResponse({"message": "Not found"}, status=404)
    body = json.loads(request.body or b"{}")
    try:
        links = services.file_many(space=space, document_ids=list(body.get("document_ids") or []),
                                   node_id=int(body.get("node_id") or 0), actor=request.user)
    except (PermissionDenied, ValidationError) as e:
        return _error(e)
    return JsonResponse({"filed": [{"document_id": x.workplace_document_id, "record_id": x.record_id}
                                   for x in links]}, status=201)


urlpatterns = [
    path("workplaces_archives/<int:pk>/candidates", candidates_view),
    path("workplaces_archives/<int:pk>/file", file_view),
]
