"""REST API of module 3: GET /api/v1/registry/modules/<name>?entity=<id>."""
from __future__ import annotations

from rest_framework.decorators import api_view
from rest_framework.response import Response

from omni.core.permissions import accessible_entities

from .services import module_sheet


@api_view(["GET"])
def module_detail(request, name: str):
    try:
        entity_id = int(request.query_params.get("entity") or 0)
    except ValueError:
        entity_id = 0
    if entity_id and not accessible_entities(request.user).filter(pk=entity_id).exists():
        entity_id = 0
    sheet = module_sheet(name, entity_id or None)
    if sheet is None:
        return Response({"message": "Not found"}, status=404)
    return Response({**sheet, "can_manage": request.user.is_superuser})
