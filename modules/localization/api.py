"""GET /api/v1/localization/context?entity= — formats of the entity for the current user."""
from __future__ import annotations

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from omni.core.permissions import accessible_entities

from .services import context


@extend_schema(parameters=[OpenApiParameter("entity", int, required=True)])
@api_view(["GET"])
def localization_context(request):
    try:
        entity_id = int(request.query_params.get("entity", ""))
    except ValueError:
        raise serializers.ValidationError({"entity": ["Required."]}) from None
    if not accessible_entities(request.user).filter(pk=entity_id).exists():
        raise NotFound()
    return Response(context(entity_id, request.user))
