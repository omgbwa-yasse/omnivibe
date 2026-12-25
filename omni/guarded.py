"""REST resource built from a model (omni.sector.resource_for) with view and write rights.

omni.sector resources only isolate entities; `guarded()` adds: list and detail limited to entities
where the user holds `read_perm`; create and update only with `write_perm` (None = read only).
"""
from __future__ import annotations

import json

from django.http import JsonResponse

from omni.core.permissions import accessible_entities, has_perm
from omni.resource import Resource
from omni.sector import resource_for


class Guarded(Resource):
    read_perm: str = ""
    write_perm: str | None = None

    def queryset(self, request):
        ok = [e for e in accessible_entities(request.user).values_list("id", flat=True)
              if has_perm(request.user, self.read_perm, entity_id=e)]
        return super().queryset(request).filter(entity_id__in=ok)

    def _write(self, request, obj, created):
        eid = obj.entity_id or request.headers.get("X-Omni-Entity")
        if not eid:
            try:
                eid = json.loads(request.body or "{}").get("entity_id")
            except (ValueError, AttributeError):
                eid = None
        if not self.write_perm or not eid or not has_perm(request.user, self.write_perm, entity_id=int(eid)):
            return JsonResponse({"message": "You do not have the right to do this.",
                                 "permission": self.write_perm}, status=403)
        return super()._write(request, obj, created)


def guarded(model, prefix: str, read_perm: str, write_perm: str | None = None, *, deletable: bool = False,
            endpoint: str | None = None) -> Guarded:
    r = resource_for(model, prefix)
    g = Guarded(model=r.model, endpoint=endpoint or r.endpoint, fields=r.fields, writable=r.writable,
                filters=r.filters, ordering=r.ordering, deletable=deletable)
    g.read_perm, g.write_perm = read_perm, write_perm
    return g


def schema_urls(prefix: str, app_label: str, resources: list[Guarded], actions: list[tuple], perms: dict) -> list:
    """`GET <prefix>/_schema` for the generic screens (/apps/<prefix>), in omni.sector's format.

    actions: [(model, name, fn, perm)]; perms: {"view": [...], "manage": [...], "operate": [...]} — a right is
    granted when the user holds one of the listed permissions on an accessible entity."""
    from django.urls import path
    from django.views.decorators.csrf import csrf_exempt

    from omni.api import _auth
    from omni.sector import SECTOR, _jsonable, describe

    SECTOR[prefix] = {"app_label": app_label, "actions": [(m, n, fn) for m, n, fn, _p in actions]}
    deletable = {r.endpoint: r.deletable for r in resources}
    writable = {r.endpoint: bool(r.write_perm) for r in resources}
    endpoints = set(deletable)

    def view(request):
        if denied := _auth(request):
            return denied
        eids = list(accessible_entities(request.user).values_list("id", flat=True))
        rights = {k: any(has_perm(request.user, p, entity_id=e) for p in v for e in eids) for k, v in perms.items()}
        if not any(rights.values()):
            return JsonResponse({"message": "You do not have the right to do this."}, status=403)
        data = describe(prefix, (request.headers.get("Accept-Language") or "fr")[:2])
        data["resources"] = [r for r in data["resources"] if r["endpoint"] in endpoints]
        for r in data["resources"]:
            r["deletable"] = deletable[r["endpoint"]]
            if not writable[r["endpoint"]]:
                for f in r["fields"]:
                    f["writable"] = False
        data["rights"] = rights
        return JsonResponse(data, json_dumps_params={"default": _jsonable})

    return [path(f"{prefix}/_schema", csrf_exempt(view))]
