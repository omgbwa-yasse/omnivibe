"""Routes of the add-on: records ready for transfer, and proposal of a transfer slip."""

import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.core.permissions import PermissionDenied, ensure_perm
from omni.vertical import _error

from . import services

M = "historical_archives"


@csrf_exempt
def candidates_view(request):
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    try:
        entity_id = int(request.GET["entity"])
        ensure_perm(request.user, f"{M}.view_transferslip", entity_id=entity_id)
    except PermissionDenied as e:
        return _error(e)
    from modules.archives.selectors import is_configured
    if not is_configured(entity_id):
        return JsonResponse({"configured": False, "records": []})
    rows = [{"id": str(d.pk), "title": d.title, "code": d.node.code, "date": d.document_date, "status": d.status}
            for d in services.candidates(entity_id)[:1000]]
    return JsonResponse({"configured": True, "records": rows}, json_dumps_params={"default": str})


@csrf_exempt
def propose_view(request):
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    body = json.loads(request.body or b"{}")
    try:
        slip = services.propose(entity_id=int(body["entity_id"]), document_ids=list(body.get("document_ids") or []),
                                parent_unit_id=body.get("parent_unit_id"), service=body.get("service", ""),
                                actor=request.user)
    except (PermissionDenied, ValidationError) as e:
        return _error(e)
    return JsonResponse({"id": slip.pk, "number": slip.number, "lines": slip.lines.count()}, status=201)


urlpatterns = [
    path("historical_archives_transfer/candidates", candidates_view),
    path("historical_archives_transfer/propose", propose_view),
]
