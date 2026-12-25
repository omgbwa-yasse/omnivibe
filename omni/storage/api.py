"""Admin API of the storage spaces (core).

    GET  storage/providers                        installed providers and their settings fields
    GET  storage/spaces?entity=                    spaces of the entity (secrets: names only)
    POST storage/spaces          {entity_id, name, provider, options, secrets, is_default}
    PATCH|DELETE storage/spaces/<id>
    POST storage/spaces/<id>/check                 writes, reads back and deletes a probe
    POST storage/spaces/<id>/backfill              copies the files already there to its mirrors
    POST storage/spaces/<id>/sync                  checks, retries the failed copies, verifies a sample
    (spaces: mirror_ids = spaces every new file is also copied to; mirror_mode = async | sync)
    GET  storage/assignments?entity=               which application / need uses which space
    POST storage/assignments     {entity_id, app, purpose, space_id}   (same app+purpose: replaced)
    DELETE storage/assignments/<id>
"""
from __future__ import annotations

import json

from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.http import JsonResponse
from django.urls import path
from django.utils.translation import gettext as _
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.models import StorageAssignment, StorageSpace
from omni.core.permissions import accessible_entities
from omni.core.secrets import encrypt_json

from . import REGISTRY, manager_can
from .replication import backfill, check_space, health, sync_all


def _body(request) -> dict:
    try:
        data = json.loads(request.body or "{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _space(s: StorageSpace) -> dict:
    cls = REGISTRY.get(s.provider)
    return {"id": s.id, "entity_id": s.entity_id, "name": s.name, "provider": s.provider,
            "provider_label": cls.label if cls else s.provider, "installed": cls is not None,
            "options": s.options, "secrets_set": sorted(s.secrets.keys()) if s.secrets_encrypted else [],
            "is_default": s.is_default, "is_active": s.is_active, "last_check_ok": s.last_check_ok,
            "last_error": s.last_error, "last_check_at": s.last_check_at.isoformat() if s.last_check_at else None,
            "apps": list(s.assignments.values_list("app", flat=True)),
            "mirror_ids": list(s.mirrors.values_list("id", flat=True)), "mirror_mode": s.mirror_mode,
            "mirror_of": list(s.mirror_of.values_list("name", flat=True)), "copies": health(s)}


def _entity(request, eid) -> tuple[int | None, JsonResponse | None]:
    try:
        eid = int(eid)
    except (TypeError, ValueError):
        return None, JsonResponse({"message": "entity is required"}, status=400)
    if not accessible_entities(request.user).filter(pk=eid).exists():
        return None, JsonResponse({"message": "Not found"}, status=404)
    if request.method != "GET" and not manager_can(request.user, eid):
        return None, JsonResponse({"message": _("You do not have the right to do this.")}, status=403)
    return eid, None


def _check(space: StorageSpace) -> None:
    check_space(space)


def _mirrors(space: StorageSpace, body: dict) -> JsonResponse | None:
    """Apply `mirror_ids` / `mirror_mode` (after save: the space needs its id)."""
    if body.get("mirror_mode") in ("async", "sync") and body["mirror_mode"] != space.mirror_mode:
        space.mirror_mode = body["mirror_mode"]
        space.save(update_fields=["mirror_mode"])
    if not isinstance(body.get("mirror_ids"), list):
        return None
    try:
        ids = {int(i) for i in body["mirror_ids"]} - {space.pk}
    except (TypeError, ValueError):
        ids = set()
    targets = list(StorageSpace.objects.filter(pk__in=ids, entity_id=space.entity_id))
    if len(targets) != len(ids):
        return JsonResponse({"message": _("Copies go only to spaces of the same entity."),
                             "errors": {"mirror_ids": [_("Unknown space.")]}}, status=400)
    if any(t.mirrors.filter(pk=space.pk).exists() for t in targets):
        return JsonResponse({"message": _("Two spaces cannot copy to each other."),
                             "errors": {"mirror_ids": [_("Copy loop.")]}}, status=400)
    space.mirrors.set(targets)
    return None


def _apply(space: StorageSpace, body: dict) -> JsonResponse | None:
    for f in ("name", "provider"):
        if f in body:
            setattr(space, f, str(body[f]).strip())
    if not space.name:
        return JsonResponse({"message": _("Name the space."), "errors": {"name": [_("Required.")]}}, status=400)
    if space.provider not in REGISTRY:
        return JsonResponse({"message": _("This provider is not installed."),
                             "errors": {"provider": [_("Choose an installed provider.")]}}, status=400)
    if isinstance(body.get("options"), dict):
        space.options = {str(k): str(v) for k, v in body["options"].items()}
    if isinstance(body.get("secrets"), dict):
        kept = space.secrets if space.secrets_encrypted else {}
        kept.update({str(k): str(v) for k, v in body["secrets"].items() if v not in (None, "")})
        space.secrets_encrypted = encrypt_json(kept) if kept else ""
    if "is_active" in body:
        space.is_active = bool(body["is_active"])
    return None


@csrf_exempt
def providers(request):
    if denied := _auth(request):
        return denied
    return JsonResponse({"data": [{"name": c.name, "label": c.label, "fields": [
        {"name": f.name, "secret": f.secret, "required": f.required, "kind": f.kind, "default": f.default}
        for f in c.fields]} for c in REGISTRY.values()]})


@csrf_exempt
def spaces(request):
    if denied := _auth(request):
        return denied
    body = _body(request) if request.method == "POST" else {}
    eid, denied = _entity(request, request.GET.get("entity") or body.get("entity_id"))
    if denied:
        return denied
    if request.method == "POST":
        space = StorageSpace(entity_id=eid)
        if bad := _apply(space, body):
            return bad
        try:
            with transaction.atomic():
                if body.get("is_default"):
                    StorageSpace.objects.filter(entity_id=eid, is_default=True).update(is_default=False)
                    space.is_default = True
                space.save()
                if bad := _mirrors(space, body):
                    transaction.set_rollback(True)
                    return bad
        except IntegrityError:
            return JsonResponse({"message": _("A space already has this name."),
                                 "errors": {"name": [_("Already used.")]}}, status=400)
        _check(space)
        return JsonResponse(_space(space), status=201)
    if request.method != "GET":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    return JsonResponse({"data": [_space(s) for s in StorageSpace.objects.filter(entity_id=eid)]})


@csrf_exempt
def space_detail(request, pk: int, op: str = ""):
    if denied := _auth(request):
        return denied
    space = StorageSpace.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
    if space is None:
        return JsonResponse({"message": "Not found"}, status=404)
    __, denied = _entity(request, space.entity_id)
    if denied:
        return denied
    if op == "check" and request.method == "POST":
        _check(space)
    elif op == "backfill" and request.method == "POST":
        added = backfill(space)
        return JsonResponse({**_space(space), "added": added})
    elif op == "sync" and request.method == "POST":
        return JsonResponse({**_space(space), "result": sync_all(entity_id=space.entity_id)})
    elif request.method == "PATCH":
        body = _body(request)
        if bad := _apply(space, body):
            return bad
        with transaction.atomic():
            if body.get("is_default"):
                StorageSpace.objects.filter(entity_id=space.entity_id, is_default=True).exclude(pk=space.pk) \
                    .update(is_default=False)
                space.is_default = True
            elif body.get("is_default") is False:
                space.is_default = False
            try:
                space.save()
            except IntegrityError:
                return JsonResponse({"message": _("A space already has this name.")}, status=400)
            if bad := _mirrors(space, body):
                transaction.set_rollback(True)
                return bad
        _check(space)
    elif request.method == "DELETE":
        try:
            space.delete()
        except ProtectedError:
            return JsonResponse({"message": _("Applications still use this space: assign them another one first.")},
                                status=409)
        return JsonResponse({}, status=204)
    elif request.method != "GET":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    return JsonResponse(_space(space))


@csrf_exempt
def assignments(request, pk: int | None = None):
    if denied := _auth(request):
        return denied
    if pk is not None:
        a = StorageAssignment.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).first()
        if a is None:
            return JsonResponse({"message": "Not found"}, status=404)
        __, denied = _entity(request, a.entity_id)
        if denied:
            return denied
        if request.method != "DELETE":
            return JsonResponse({"message": "Method not allowed"}, status=405)
        a.delete()
        return JsonResponse({}, status=204)
    body = _body(request) if request.method == "POST" else {}
    eid, denied = _entity(request, request.GET.get("entity") or body.get("entity_id"))
    if denied:
        return denied
    if request.method == "POST":
        app = str(body.get("app", "")).strip()
        purpose = str(body.get("purpose", "")).strip()
        space = StorageSpace.objects.filter(pk=body.get("space_id") or 0, entity_id=eid).first()
        if not app or space is None:
            return JsonResponse({"message": _("Choose an application and a space."),
                                 "errors": {"app" if not app else "space_id": [_("Required.")]}}, status=400)
        StorageAssignment.objects.update_or_create(entity_id=eid, app=app, purpose=purpose,
                                                   defaults={"space": space})
    elif request.method != "GET":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    rows = StorageAssignment.objects.filter(entity_id=eid).select_related("space").order_by("app", "purpose")
    return JsonResponse({"data": [{"id": a.id, "app": a.app, "purpose": a.purpose, "space_id": a.space_id,
                                   "space": a.space.name} for a in rows]})


urlpatterns = [
    path("storage/providers", providers),
    path("storage/spaces", spaces),
    path("storage/spaces/<int:pk>", space_detail),
    path("storage/spaces/<int:pk>/<slug:op>", space_detail),
    path("storage/assignments", assignments),
    path("storage/assignments/<int:pk>", assignments),
]
