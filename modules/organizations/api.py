"""REST API of module 1 (mounted under /api/v1/org/). Thin views: input → service → JSON."""
from __future__ import annotations

import datetime as dt

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.translation import gettext as _
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from omni.core.models import Assignment, Entity, Position, Unit
from omni.core.permissions import ensure_perm, has_perm, permissions_in

from . import permissions as P
from . import services as svc


def _entity_id(request) -> int:
    try:
        return int(request.query_params.get("entity") or request.data.get("entity_id") or 0)
    except (TypeError, ValueError):
        return 0


def _date(value, field: str) -> dt.date | None:
    if not value:
        return None
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError as e:
        raise ValidationError({field: [_("Invalid date.")]}) from e


def _person(u) -> dict:
    return {"id": u.pk, "username": u.get_username(), "name": u.get_full_name() or u.get_username()}


def _assignment(a: Assignment) -> dict:
    today = timezone.localdate()
    return {"id": a.pk, "user": _person(a.user), "position_id": a.position_id, "kind": a.kind, "note": a.note,
            "starts_on": a.starts_on.isoformat(), "ends_on": a.ends_on.isoformat() if a.ends_on else None,
            "active": a.is_active(today),
            "delegated_by": _person(a.delegated_by) if a.delegated_by_id else None}


def _position(p: Position, assignments: list[Assignment]) -> dict:
    return {"id": p.pk, "unit_id": p.unit_id, "title": p.title, "is_active": p.is_active,
            "assignments": [_assignment(a) for a in assignments]}


def _unit(u: Unit) -> dict:
    return {"id": u.pk, "entity_id": u.entity_id, "parent_id": u.parent_id, "name": u.name, "code": u.code,
            "is_active": u.is_active}


@api_view(["GET"])
def tree(request):
    """Organisation chart of an entity: units with their positions and current/future holders."""
    entity_id = _entity_id(request)
    get_object_or_404(Entity, pk=entity_id)
    if not has_perm(request.user, P.MANAGE, entity_id=entity_id):
        ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    archived = request.query_params.get("archived") == "true"
    today = timezone.localdate()
    current = Assignment.objects.filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today)).select_related(
        "user", "delegated_by").order_by("starts_on")
    units = Unit.objects.filter(entity_id=entity_id).order_by("name")
    positions = Position.objects.filter(unit__entity_id=entity_id).prefetch_related(
        Prefetch("assignments", queryset=current, to_attr="current")).order_by("title")
    if not archived:
        units = units.filter(is_active=True)
        positions = positions.filter(is_active=True)
    by_unit: dict[int, list[dict]] = {}
    for p in positions:
        by_unit.setdefault(p.unit_id, []).append(_position(p, p.current))
    return Response({
        "entity_id": entity_id,
        "can": permissions_in(request.user, entity_id, P.ALL),
        "units": [{**_unit(u), "positions": by_unit.get(u.pk, [])} for u in units],
    })


@api_view(["POST"])
def units(request):
    u = svc.create_unit(actor=request.user, entity_id=_entity_id(request), name=str(request.data.get("name", "")),
                        code=str(request.data.get("code", "")), parent_id=request.data.get("parent_id") or None)
    return Response(_unit(u), status=status.HTTP_201_CREATED)


@api_view(["PATCH"])
def unit_detail(request, pk: int):
    u = get_object_or_404(Unit, pk=pk)
    kw: dict = {k: str(request.data[k]) for k in ("name", "code") if k in request.data}
    if "parent_id" in request.data:
        kw["parent_id"] = request.data["parent_id"] or None
    return Response(_unit(svc.update_unit(actor=request.user, unit=u, **kw)))


@api_view(["POST"])
def unit_action(request, pk: str, action: str):
    u = get_object_or_404(Unit, pk=int(pk))
    fn = {"archive": svc.archive_unit, "restore": svc.restore_unit}[action]
    return Response(_unit(fn(actor=request.user, unit=u)))


@api_view(["POST"])
def positions(request):
    unit = get_object_or_404(Unit, pk=request.data.get("unit_id") or 0)
    p = svc.create_position(actor=request.user, unit=unit, title=str(request.data.get("title", "")))
    return Response(_position(p, []), status=status.HTTP_201_CREATED)


@api_view(["PATCH"])
def position_detail(request, pk: int):
    p = get_object_or_404(Position.objects.select_related("unit"), pk=pk)
    p = svc.rename_position(actor=request.user, position=p, title=str(request.data.get("title", "")))
    return Response(_position(p, []))


@api_view(["POST"])
def position_action(request, pk: str, action: str):
    p = get_object_or_404(Position.objects.select_related("unit"), pk=int(pk))
    fn = {"archive": svc.archive_position, "restore": svc.restore_position}[action]
    return Response(_position(fn(actor=request.user, position=p), []))


@api_view(["GET", "POST"])
def assignments(request):
    if request.method == "POST":
        pos = get_object_or_404(Position.objects.select_related("unit"), pk=request.data.get("position_id") or 0)
        user = get_object_or_404(get_user_model(), pk=request.data.get("user_id") or 0)
        a = svc.assign(actor=request.user, position=pos, user=user,
                       starts_on=_date(request.data.get("starts_on"), "starts_on"),
                       ends_on=_date(request.data.get("ends_on"), "ends_on"),
                       kind=str(request.data.get("kind") or Assignment.Kind.REGULAR),
                       note=str(request.data.get("note", "")))
        return Response(_assignment(a), status=status.HTTP_201_CREATED)
    entity_id = _entity_id(request)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    qs = Assignment.objects.filter(position__unit__entity_id=entity_id).select_related(
        "user", "delegated_by", "position__unit").order_by("-starts_on")
    if user_id := request.query_params.get("user"):
        qs = qs.filter(user_id=user_id)
    if request.query_params.get("active") == "true":
        today = timezone.localdate()
        qs = qs.filter(starts_on__lte=today).filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today))
    data = [{**_assignment(a), "position": a.position.title, "unit": a.position.unit.name} for a in qs[:500]]
    return Response({"data": data, "total": len(data)})


@api_view(["POST"])
def assignment_end(request, pk: int):
    a = get_object_or_404(Assignment.objects.select_related("position__unit", "user"), pk=pk)
    a = svc.end_assignment(actor=request.user, assignment=a, ends_on=_date(request.data.get("ends_on"), "ends_on"))
    return Response(_assignment(a))


@api_view(["PATCH"])
def entity_detail(request, pk: int):
    e = get_object_or_404(Entity, pk=pk)
    fields = {k: request.data[k] for k in svc.ENTITY_FIELDS if k in request.data}
    e = svc.update_entity(actor=request.user, entity=e, **fields)
    return Response({"id": e.pk, **{k: getattr(e, k) for k in svc.ENTITY_FIELDS}})
