"""REST API of module 6: /api/v1/audit/logs, /audit/logs.csv, /audit/logins."""
from __future__ import annotations

from django.http import HttpResponse
from rest_framework.decorators import api_view
from rest_framework.response import Response

from omni.core.permissions import permissions_in

from . import permissions as P
from . import services as svc

MAX_EXPORT = 50_000


def _entity_id(request) -> int | None:
    try:
        return int(request.query_params.get("entity") or 0) or None
    except ValueError:
        return None


def _page(request, qs, serialize):
    limit = min(int(request.query_params.get("limit", 50)), 200)
    offset = int(request.query_params.get("offset", 0))
    return {"data": [serialize(o) for o in qs[offset:offset + limit]], "total": qs.count(),
            "limit": limit, "offset": offset}


def _line(r) -> dict:
    return {"id": r.pk, "at": r.at.isoformat(), "action": r.action, "object_type": r.object_type,
            "object_id": r.object_id, "data": r.data, "entity_id": r.entity_id,
            "actor": {"id": r.actor_id, "name": r.actor.get_full_name() or r.actor.get_username()}
            if r.actor_id else None}


def _login(e) -> dict:
    return {"id": e.pk, "at": e.at.isoformat(), "username": e.username, "user_id": e.user_id,
            "outcome": e.outcome, "ip": e.ip, "user_agent": e.user_agent}


@api_view(["GET"])
def logs(request):
    entity_id = _entity_id(request)
    qs = svc.actions(actor=request.user, entity_id=entity_id, params=request.query_params)
    page = _page(request, qs, _line)
    page["can"] = permissions_in(request.user, entity_id, P.ALL) if entity_id else []
    return Response(page)


@api_view(["GET"])
def logs_csv(request):
    qs = svc.actions(actor=request.user, entity_id=_entity_id(request), params=request.query_params)
    resp = HttpResponse(svc.to_csv(qs[:MAX_EXPORT]), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = 'attachment; filename="audit.csv"'
    return resp


@api_view(["GET"])
def logins(request):
    qs = svc.logins(actor=request.user, entity_id=_entity_id(request), params=request.query_params)
    return Response(_page(request, qs, _login))
