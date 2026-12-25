"""Marketplace: every optional application of the installation, installed or not, for one entity.

Installing or switching off only changes `Entity.enabled_modules` (omni.core.activation): records are never
deleted. A module that is off is hidden and refused by the permission engine; switched on again, its records
are back as they were.

GET  /api/v1/marketplace?entity=<id>                        the catalogue
GET  /api/v1/marketplace/<module>?entity=<id>               one app, with the number of its records
POST /api/v1/marketplace/<module>/install    {"entity": id} administrators only
POST /api/v1/marketplace/<module>/uninstall  {"entity": id} administrators only
"""
from __future__ import annotations

import json
import re
from functools import cache
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from omni.core.activation import enabled_set, is_enabled, optional_modules, set_enabled_modules
from omni.core.permissions import PermissionDenied, accessible_entities


def _graph():
    return settings.OMNI_GRAPH


@cache
def _description(name: str) -> str:
    """First paragraph of the module's README (one sentence or two), for the card."""
    m = _graph().manifests[name]
    readme = Path(m.path).parent / "README.md" if getattr(m, "path", None) else None
    if not readme or not readme.exists():
        return ""
    for line in readme.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith(("#", "-", "*", ">", "|", "```")):
            text = re.sub(r"[`*_]", "", line)
            return text if len(text) <= 220 else text[:217].rsplit(" ", 1)[0] + "…"
    return ""


def _config(name: str):
    return next((c for c in apps.get_app_configs()
                 if getattr(getattr(c, "manifest", None), "name", None) == name), None)


def record_count(name: str, entity_id: int) -> int:
    """Records the module holds for the entity (every model with an entity), whether it is on or off."""
    cfg = _config(name)
    if cfg is None:
        return 0
    total = 0
    for model in cfg.get_models():
        if any(f.name == "entity" for f in model._meta.concrete_fields):
            total += model._base_manager.filter(entity_id=entity_id).count()
    return total


def _dependents(name: str, entity_id: int) -> list[str]:
    """Installed modules that need `name` (it cannot be switched off while they are on)."""
    graph = _graph()
    return sorted(m for m in optional_modules()
                  if m != name and name in graph.closure(m) and is_enabled(m, entity_id))


def _row(name: str, entity_id: int) -> dict:
    m = _graph().manifests[name]
    return {"name": name, "number": m.number, "label": m.label, "kind": m.kind, "category": m.category,
            "version": m.version, "description": _description(name), "installed": is_enabled(name, entity_id),
            "requires": [r for r in m.all_requires if r in optional_modules()]}


def _entity(request, entity_id):
    from omni.api import _auth
    if denied := _auth(request):
        return None, denied
    try:
        entity = accessible_entities(request.user).get(pk=int(entity_id))
    except (TypeError, ValueError, Exception):
        return None, JsonResponse({"message": "entity is required."}, status=400)
    return entity, None


def catalogue_view(request):
    entity, denied = _entity(request, request.GET.get("entity"))
    if denied:
        return denied
    data = sorted((_row(n, entity.pk) for n in optional_modules()), key=lambda r: r["label"].lower())
    return JsonResponse({"data": data, "can_manage": request.user.is_superuser})


def detail_view(request, module: str):
    entity, denied = _entity(request, request.GET.get("entity"))
    if denied:
        return denied
    if module not in optional_modules():
        return JsonResponse({"message": "Unknown application."}, status=404)
    row = _row(module, entity.pk)
    row["records"] = record_count(module, entity.pk)
    row["required_by"] = _dependents(module, entity.pk)
    return JsonResponse(row)


@csrf_exempt
def action_view(request, module: str, action: str):
    if request.method != "POST":
        return JsonResponse({"message": "POST only."}, status=405)
    try:
        body = json.loads(request.body or "{}")
    except ValueError:
        body = {}
    entity, denied = _entity(request, body.get("entity"))
    if denied:
        return denied
    if module not in optional_modules() or action not in ("install", "uninstall"):
        return JsonResponse({"message": "Unknown application."}, status=404)
    if not request.user.is_superuser:
        return JsonResponse({"message": "Only administrators can install or switch off applications."}, status=403)
    if action == "uninstall" and (needed := _dependents(module, entity.pk)):
        # RG02 of the registry: an app stays on while an installed app depends on it.
        labels = ", ".join(_graph().manifests[n].label for n in needed)
        return JsonResponse({"message": f"{_graph().manifests[module].label} est nécessaire à : {labels}.",
                             "required_by": needed}, status=422)
    current = enabled_set(entity.pk)
    installed = set(optional_modules()) if current is None else set(current)
    wanted = installed | {module} if action == "install" else installed - {module}
    try:
        set_enabled_modules(actor=request.user, entity=entity, modules=sorted(wanted))
    except PermissionDenied:
        return JsonResponse({"message": "Only administrators can install or switch off applications."}, status=403)
    except ValidationError as err:
        return JsonResponse({"message": "; ".join(sum(err.message_dict.values(), []))}, status=422)
    row = _row(module, entity.pk)
    row["records"] = record_count(module, entity.pk)
    return JsonResponse(row)
