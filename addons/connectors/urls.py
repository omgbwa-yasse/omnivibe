"""API of the connectors brick."""
from __future__ import annotations

from django.core.exceptions import PermissionDenied as DjangoDenied
from django.core.exceptions import ValidationError
from django.urls import path
from rest_framework.decorators import api_view
from rest_framework.response import Response

from omni.core.permissions import PermissionDenied

from . import services as s


def entity_of(request) -> int:
    raw = request.query_params.get("entity") or (request.data or {}).get("entity")
    try:
        return int(raw)
    except (TypeError, ValueError):
        raise ValidationError({"entity": "Entité manquante."}) from None


def guard(methods):
    """Turn the service errors into 403 / 400 with French messages."""
    def wrap(fn):
        def view(request, *a, **kw):
            try:
                return fn(request, *a, **kw)
            except (PermissionDenied, DjangoDenied) as e:
                return Response({"message": str(e) or "Accès refusé."}, status=403)
            except ValidationError as e:
                errors = e.message_dict if hasattr(e, "error_dict") else {"detail": e.messages}
                return Response({"message": " ".join(m for v in errors.values() for m in v), "errors": errors},
                                status=400)
        view.__name__ = fn.__name__
        return api_view(methods)(view)
    return wrap


@guard(["GET"])
def overview(request):
    return Response({"items": s.overview(request.user, entity_of(request))})


@guard(["POST"])
def test(request, name):
    return Response(s.test(request.user, name, entity_of(request)))


@guard(["GET"])
def log(request, name):
    return Response({"items": s.journal(request.user, name, entity_of(request))})


urlpatterns = [
    path("connectors", overview),
    path("connectors/<str:name>/test", test),
    path("connectors/<str:name>/log", log),
]
