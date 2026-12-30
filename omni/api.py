"""REST API v1 consumed by the Next.js front end (outlet-orm, `queryStrategy: "django"`).

List responses use the offset format understood by outlet-orm's ApiPaginator:
    {"data": [...], "total": n, "limit": l, "offset": o}
Filters follow Django lookups: `name__icontains`, `country__in`, `ordering=-name`.
Every request must carry a user token (`Authorization: Token <key>`, from
/api/v1/auth/login). Users only see the entities where they hold a right.
"""
from __future__ import annotations

import json

from django.conf import settings
from django.core.exceptions import FieldError, ValidationError
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed

from omni.core.models import Entity, Organisation
from omni.core.permissions import accessible_entities

MAX_LIMIT = 200
RESERVED = {"limit", "offset", "ordering", "fields", "include", "q", "starts"}


def _auth(request):
    """Authenticate with the DRF token; sets request.user. Returns a 401 response or None."""
    try:
        result = TokenAuthentication().authenticate(request)
    except AuthenticationFailed as e:
        return JsonResponse({"message": str(e.detail)}, status=401)
    if result is None and not request.user.is_authenticated:
        return JsonResponse({"message": "Authentication required."}, status=401)
    if result is not None:
        request.user = result[0]
    from omni.core.two_factor import SetupRequiredPermission, setup_required
    if setup_required(request.user):
        return JsonResponse({"message": str(SetupRequiredPermission.message),
                             "code": SetupRequiredPermission.code}, status=403)
    return None


def _paginate(request, qs, serialize, allowed_filters):
    filters = {}
    for key, value in request.GET.items():
        if key in RESERVED:
            continue
        if key.split("__")[0] not in allowed_filters:
            return JsonResponse({"message": f"Unknown filter: {key}"}, status=400)
        if key.endswith("__in"):
            value = value.split(",")
        elif key.endswith("__isnull"):
            value = value == "true"
        filters[key] = value
    try:
        from omni.resource import search
        qs = search(qs.filter(**filters), request.GET.get("q", "").strip(), request.GET.get("starts", "").strip()[:1])
        if ordering := request.GET.get("ordering"):
            qs = qs.order_by(*ordering.split(","))
    except (FieldError, ValidationError, ValueError) as e:
        return JsonResponse({"message": str(e)}, status=400)
    limit = min(int(request.GET.get("limit", 50)), MAX_LIMIT)
    offset = int(request.GET.get("offset", 0))
    total = qs.count()
    data = [serialize(o) for o in qs[offset:offset + limit]]
    return JsonResponse({"data": data, "total": total, "limit": limit, "offset": offset})


def _entity(e: Entity) -> dict:
    return {
        "id": e.id, "name": e.name, "organisation_id": e.organisation_id,
        "organisation_name": e.organisation.name, "country": e.country,
        "currency": e.currency, "country_pack": e.country_pack,
        "enabled_modules": e.enabled_modules,
    }


@require_http_methods(["GET"])
def modules(request):
    if denied := _auth(request):
        return denied
    from omni.core.activation import is_enabled
    from omni.marketplace import _description
    graph = settings.OMNI_GRAPH
    try:
        entity_id = int(request.GET.get("entity") or 0)
    except ValueError:
        entity_id = 0
    # ?details=1 adds the presentation of each module (list display of the applications page).
    details = request.GET.get("details") == "1"
    data = []
    for name in settings.OMNI_MODULES:
        m = graph.manifests[name]
        data.append({
            "id": name, "name": name, "number": m.number, "label": m.label,
            "kind": m.kind, "category": m.category, "version": m.version,
            "parent": m.parent, "status": m.status, "requires": list(m.all_requires),
            "depth": max(graph.depth(name) - 1, 0),
            "enabled": is_enabled(name, entity_id) if entity_id else True,
            **({"description": _description(name)} if details else {}),
        })
    return JsonResponse({"data": data, "total": len(data), "limit": len(data), "offset": 0})


@csrf_exempt
@require_http_methods(["GET", "POST"])
def entities(request):
    if denied := _auth(request):
        return denied
    if request.method == "POST":
        if not request.user.is_superuser:
            return JsonResponse({"message": "Only administrators can create entities."}, status=403)
        try:
            body = json.loads(request.body or "{}")
            org, _ = Organisation.objects.get_or_create(
                name=body.pop("organisation_name", None) or "Default organisation")
            e = Entity(organisation=org, **{k: body[k] for k in
                       ("name", "country", "currency", "country_pack") if k in body})
            e.full_clean()
            e.save()
        except (ValueError, TypeError) as err:
            return JsonResponse({"message": str(err)}, status=400)
        except ValidationError as err:
            return JsonResponse({"message": "Invalid data", "errors": err.message_dict}, status=422)
        return JsonResponse(_entity(e), status=201)
    qs = accessible_entities(request.user).select_related("organisation").order_by("name")
    return _paginate(request, qs, _entity, {"name", "country", "currency", "organisation_id", "id"})


@csrf_exempt
@require_http_methods(["GET", "PATCH"])
def entity_detail(request, pk: int):
    if denied := _auth(request):
        return denied
    e = accessible_entities(request.user).select_related("organisation").filter(pk=pk).first()
    if not e:
        return JsonResponse({"message": "Not found"}, status=404)
    if request.method == "PATCH":
        from omni.core.activation import set_enabled_modules
        from omni.core.permissions import PermissionDenied
        try:
            body = json.loads(request.body or "{}")
            if "enabled_modules" in body:
                set_enabled_modules(actor=request.user, entity=e, modules=list(body["enabled_modules"] or []))
        except PermissionDenied:
            return JsonResponse({"message": "Only administrators can change the modules of an entity."}, status=403)
        except (ValueError, TypeError) as err:
            return JsonResponse({"message": str(err)}, status=400)
        except ValidationError as err:
            return JsonResponse({"message": "Invalid data", "errors": err.message_dict}, status=422)
    return JsonResponse(_entity(e))
