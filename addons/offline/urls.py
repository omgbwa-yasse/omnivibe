"""API of the offline brick, for signed-in staff (token of the field app)."""
from __future__ import annotations

from django.core.exceptions import PermissionDenied as DjangoDenied
from django.core.exceptions import ValidationError
from django.urls import path
from rest_framework.decorators import api_view
from rest_framework.response import Response

from omni.core.permissions import PermissionDenied

from . import services as s


def _entity(request) -> int:
    raw = request.query_params.get("entity") or (request.data or {}).get("entity")
    try:
        return int(raw)
    except (TypeError, ValueError):
        raise ValidationError({"entity": "Entité manquante."}) from None


def _guard(fn):
    def view(request, app):
        try:
            return fn(request, app, _entity(request))
        except (PermissionDenied, DjangoDenied) as e:
            return Response({"detail": str(e) or "Accès refusé."}, status=403)
        except ValidationError as e:
            return Response(e.message_dict if hasattr(e, "error_dict") else {"detail": e.messages}, status=400)
    view.__name__ = fn.__name__
    return api_view(["GET", "POST"])(view)


@_guard
def snapshot(request, app, entity):
    return Response(s.snapshot(request.user, app, entity))


@_guard
def sync(request, app, entity):
    ops = (request.data or {}).get("operations") or []
    if not isinstance(ops, list):
        raise ValidationError({"operations": "Liste attendue."})
    return Response({"results": s.sync(request.user, app, entity, ops, str(request.data.get("device") or ""))})


@_guard
def journal(request, app, entity):
    return Response({"results": s.journal(request.user, app, entity)})


urlpatterns = [
    path("offline/<str:app>/snapshot", snapshot),
    path("offline/<str:app>/sync", sync),
    path("offline/<str:app>/journal", journal),
]
