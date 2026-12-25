"""REST API of module 2 (mounted under /api/v1/users/ and /api/v1/grants/). Thin views."""
from __future__ import annotations

import datetime as dt

from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext as _
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from omni.core import two_factor
from omni.core.models import Grant, Position
from omni.core.permissions import permissions_in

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


def _int(value, field: str, default: int) -> int:
    try:
        return int(value) if value not in (None, "") else default
    except (TypeError, ValueError) as e:
        raise ValidationError({field: [_("Enter a whole number.")]}) from e


def _user(u) -> dict:
    return {"id": u.pk, "username": u.get_username(), "first_name": u.first_name, "last_name": u.last_name,
            "name": u.get_full_name() or u.get_username(), "email": u.email, "is_active": u.is_active,
            "is_superuser": u.is_superuser, "last_login": u.last_login.isoformat() if u.last_login else None,
            "two_factor": two_factor.is_enabled(u)}


def _grant_profile(g: Grant) -> dict | None:
    """{"module", "profile"} of the profile that created the grant, None for a grant given by hand."""
    try:
        p = g.profile_link.assignment.profile
    except Exception:
        return None
    return {"module": p.module, "profile": p.label}


def _grant(g: Grant) -> dict:
    return {"id": g.pk, "permission": g.permission, "scope": g.scope, "deny": g.deny, "profile": _grant_profile(g),
            "position": {"id": g.position_id, "title": g.position.title, "unit": g.position.unit.name}
            if g.position is not None else None,
            "user": {"id": g.user_id, "name": g.user.get_full_name() or g.user.get_username()}
            if g.user is not None else None,
            "valid_from": g.valid_from.isoformat() if g.valid_from else None,
            "valid_until": g.valid_until.isoformat() if g.valid_until else None}


@api_view(["GET", "POST"])
def users(request):
    entity_id = _entity_id(request)
    if request.method == "POST":
        d = request.data
        pos = get_object_or_404(Position.objects.select_related("unit"), pk=d["position_id"]) \
            if d.get("position_id") else None
        u = svc.create_user(actor=request.user, entity_id=entity_id, username=str(d.get("username", "")),
                            password=str(d.get("password", "")), first_name=str(d.get("first_name", "")),
                            last_name=str(d.get("last_name", "")), email=str(d.get("email", "")), position=pos,
                            starts_on=_date(d.get("starts_on"), "starts_on"))
        return Response(_user(u), status=status.HTTP_201_CREATED)
    qs = svc.visible_users(actor=request.user, entity_id=entity_id,
                           unassigned=request.query_params.get("unassigned") == "true")
    if q := request.query_params.get("q"):
        from django.db.models import Q
        qs = qs.filter(Q(username__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q)
                       | Q(email__icontains=q))
    if request.query_params.get("active") in ("true", "false"):
        qs = qs.filter(is_active=request.query_params["active"] == "true")
    limit = min(max(_int(request.query_params.get("limit"), "limit", 100), 1), 500)
    offset = max(_int(request.query_params.get("offset"), "offset", 0), 0)
    return Response({"data": [_user(u) for u in qs[offset:offset + limit]], "total": qs.count(),
                     "limit": limit, "offset": offset,
                     "can": permissions_in(request.user, entity_id, P.ALL) if entity_id else []})


def _target(request, pk: int):
    return get_object_or_404(svc.User, pk=pk)


@api_view(["GET", "PATCH"])
def user_detail(request, pk: int):
    entity_id = _entity_id(request)
    u = _target(request, pk)
    if request.method == "PATCH":
        fields = {k: request.data[k] for k in ("first_name", "last_name", "email") if k in request.data}
        u = svc.update_profile(actor=request.user, user=u, entity_id=entity_id, **fields)
    else:
        svc.visible_users(actor=request.user, entity_id=entity_id)        # checks users.view_users
        if not request.user.is_superuser and not svc.members(entity_id).filter(pk=u.pk).exists():
            return Response({"message": _("Not found.")}, status=404)
    return Response({**_user(u), "rights": svc.effective(actor=request.user, user=u, entity_id=entity_id)})


@api_view(["POST"])
def user_action(request, pk: str, action: str):
    entity_id = _entity_id(request)
    u = _target(request, int(pk))
    if action == "password":
        u = svc.reset_password(actor=request.user, user=u, entity_id=entity_id,
                               password=str(request.data.get("password", "")))
    else:
        fn = {"deactivate": svc.deactivate_user, "reactivate": svc.reactivate_user}[action]
        u = fn(actor=request.user, user=u, entity_id=entity_id)
    return Response(_user(u))


@api_view(["GET"])
def catalog(request):
    return Response({"data": svc.catalog()})


@api_view(["GET", "POST"])
def grants(request):
    entity_id = _entity_id(request)
    if request.method == "POST":
        d = request.data
        pos = get_object_or_404(Position.objects.select_related("unit"), pk=d["position_id"]) \
            if d.get("position_id") else None
        user = get_object_or_404(svc.User, pk=d["user_id"]) if d.get("user_id") else None
        g = svc.add_grant(actor=request.user, entity_id=entity_id, permission=str(d.get("permission", "")),
                          position=pos, user=user, scope=str(d.get("scope") or Grant.Scope.ENTITY),
                          deny=bool(d.get("deny")), valid_from=_date(d.get("valid_from"), "valid_from"),
                          valid_until=_date(d.get("valid_until"), "valid_until"))
        return Response(_grant(g), status=status.HTTP_201_CREATED)
    qs = svc.grants(actor=request.user, entity_id=entity_id)
    if pid := request.query_params.get("position"):
        qs = qs.filter(position_id=pid)
    if uid := request.query_params.get("user"):
        qs = qs.filter(user_id=uid)
    return Response({"data": [_grant(g) for g in qs], "can": permissions_in(request.user, entity_id, P.ALL)})


@api_view(["DELETE"])
def grant_detail(request, pk: int):
    g = get_object_or_404(Grant.objects.select_related("position__unit"), pk=pk)
    svc.remove_grant(actor=request.user, grant=g)
    return Response(status=status.HTTP_204_NO_CONTENT)


# ---- F05 Access profiles per application ------------------------------------------------------

def _profile(p, used: int = 0) -> dict:
    return {"id": p.pk, "module": p.module, "code": p.code, "label": p.label, "description": p.description,
            "level": p.level, "permissions": p.permissions, "is_system": p.is_system, "positions": used}


@api_view(["GET", "POST"])
def profiles(request):
    """GET: the apps installed for the entity, their rights and profiles (standard ones created on first read)."""
    from django.db.models import Count

    from omni.core.activation import is_enabled
    from omni.core.permissions import ensure_perm

    from . import profiles as prof
    from .models import AccessProfile
    entity_id = _entity_id(request)
    if request.method == "POST":
        d = request.data
        p = prof.create_profile(actor=request.user, entity_id=entity_id, module=str(d.get("module", "")),
                                label=str(d.get("label", "")), description=str(d.get("description", "")),
                                permissions=[str(x) for x in d.get("permissions") or []])
        return Response(_profile(p), status=status.HTTP_201_CREATED)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    rights = prof.module_rights()
    installed = [m for m in rights if is_enabled(m, entity_id)]
    prof.ensure_defaults(entity_id, installed)
    qs = (AccessProfile.objects.filter(entity_id=entity_id, module__in=installed)
          .annotate(n=Count("assignments")).order_by("module", "is_system", "code"))
    by_module: dict[str, list] = {}
    for p in qs:
        by_module.setdefault(p.module, []).append(_profile(p, p.n))
    order = {"admin": 0, "manager": 1, "reader": 2}
    data = [{"module": m, "label": rights[m]["label"],
             "rights": [{"permission": r["permission"], "description": r["description"], "object": r["object"]}
                        for r in rights[m]["rights"]],
             "profiles": sorted(by_module.get(m, []), key=lambda x: (order.get(x["level"], 3), x["label"]))}
            for m in installed]
    return Response({"data": data, "can": permissions_in(request.user, entity_id, P.ALL)})


@api_view(["PATCH", "DELETE"])
def profile_detail(request, pk: int):
    from . import profiles as prof
    from .models import AccessProfile
    p = get_object_or_404(AccessProfile, pk=pk)
    if request.method == "DELETE":
        prof.delete_profile(actor=request.user, profile=p)
        return Response(status=status.HTTP_204_NO_CONTENT)
    d = request.data
    perms = d.get("permissions")
    p = prof.update_profile(actor=request.user, profile=p,
                            permissions=[str(x) for x in perms] if perms is not None else None,
                            label=d.get("label"), description=d.get("description"))
    return Response(_profile(p, p.assignments.count()))


def _assignment(a) -> dict:
    return {"id": a.pk, "scope": a.scope, "position": {"id": a.position_id, "title": a.position.title,
                                                       "unit": a.position.unit.name},
            "profile": _profile(a.profile)}


@api_view(["GET", "POST"])
def profile_assignments(request):
    """GET ?entity=&position=: profiles held by positions; POST {position_id, profile_id, scope}."""
    from omni.core.permissions import ensure_perm

    from . import profiles as prof
    from .models import AccessProfile, ProfileAssignment
    if request.method == "POST":
        d = request.data
        pos = get_object_or_404(Position.objects.select_related("unit"), pk=d.get("position_id"))
        profile = get_object_or_404(AccessProfile, pk=d.get("profile_id"))
        a = prof.assign(actor=request.user, position=pos, profile=profile,
                        scope=str(d.get("scope") or Grant.Scope.ENTITY))
        return Response(_assignment(a), status=status.HTTP_201_CREATED)
    entity_id = _entity_id(request)
    ensure_perm(request.user, P.VIEW, entity_id=entity_id)
    qs = ProfileAssignment.objects.filter(position__unit__entity_id=entity_id).select_related(
        "position__unit", "profile").order_by("position__unit__name", "position__title", "profile__module")
    if pid := request.query_params.get("position"):
        qs = qs.filter(position_id=pid)
    return Response({"data": [_assignment(a) for a in qs]})


@api_view(["DELETE"])
def profile_assignment_detail(request, pk: int):
    from . import profiles as prof
    from .models import ProfileAssignment
    a = get_object_or_404(ProfileAssignment.objects.select_related("position__unit", "profile"), pk=pk)
    prof.unassign(actor=request.user, assignment=a)
    return Response(status=status.HTTP_204_NO_CONTENT)
