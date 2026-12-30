"""Configuration endpoints shared by every module (omni-module-builder §8 "API", §3.9 transport).

    GET    /api/v1/config/<module>/settings?entity=      parameters by section, with source and lock
    PUT    /api/v1/config/<module>/settings              {entity_id, key, value, imposed?}
    DELETE /api/v1/config/<module>/settings?entity=&key= back to the inherited value
    GET    /api/v1/config/<module>/status?entity=        configuration checks C..
    GET    /api/v1/config/<module>/sequences?entity=     patterns and preview of the next number
    GET    /api/v1/config/export?entity=                 YAML of the entity's configuration
    POST   /api/v1/config/import?entity=&dry_run=1       YAML in; dry run reports without writing
"""
from __future__ import annotations

import yaml
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import Http404, HttpResponse
from django.utils import timezone
from django.utils.translation import gettext as _
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import BaseParser, JSONParser
from rest_framework.response import Response

from . import configuration, sequences
from . import settings as st
from .models import Entity, SettingValue
from .permissions import accessible_entities, has_perm

EXPORT_VERSION = 1


def _entity(request, raw) -> Entity:
    entity = accessible_entities(request.user).filter(pk=raw or 0).first()
    if entity is None:
        raise Http404
    return entity


def _module_or_404(module: str) -> None:
    if not any(m.name == module for m in st._manifests()):
        raise Http404


def _can_edit(user, s: st.SettingSpec, entity_id: int) -> bool:
    return bool(getattr(user, "is_superuser", False) or (s.editable_by and has_perm(user, s.editable_by,
                                                                                    entity_id=entity_id)))


def _describe(user, s: st.SettingSpec, entity: Entity) -> dict:
    r = st.resolve(s.module, s.key, entity=entity)
    local = SettingValue.objects.filter(module=s.module, key=s.key, level="entity", target_id=entity.pk).exists()
    return {"key": s.key, "code": s.code, "type": s.type, "section": s.section, "label": s.label, "help": s.help,
            "default": s.default, "value": r.value, "source": r.source, "imposed": r.imposed, "overridden": local,
            "choices": list(s.choices), "min": s.min, "max": s.max, "scope": list(s.scope),
            "editable": (_can_edit(user, s, entity.pk) and "entity" in s.scope
                         and not (r.imposed and r.source != "entity")),
            "locked": st.is_locked(s, entity.pk), "depends_on": s.depends_on}


@api_view(["GET", "PUT", "POST", "DELETE"])
def settings_view(request, module: str):
    """PUT or POST {entity_id, key, value} writes; DELETE, or POST with "reset": true, goes back to inherited."""
    _module_or_404(module)
    if request.method == "GET":
        entity = _entity(request, request.query_params.get("entity"))
        return Response([_describe(request.user, s, entity) for s in st.specs(module).values()])
    data = request.query_params if request.method == "DELETE" else request.data
    entity = _entity(request, data.get("entity_id") or data.get("entity"))
    key = str(data.get("key") or "")
    try:
        s = st.spec(module, key)
    except LookupError:
        raise ValidationError({"key": [_("Unknown parameter.")]}) from None
    if request.method == "PUT" or (request.method == "POST" and not data.get("reset")):
        st.set_setting(module, key, data.get("value"), actor=request.user, level="entity", target_id=entity.pk,
                       imposed=bool(data.get("imposed")))
    else:
        st.reset_setting(module, key, actor=request.user, level="entity", target_id=entity.pk)
    return Response(_describe(request.user, s, entity))


@api_view(["GET"])
def status_view(request, module: str):
    _module_or_404(module)
    entity = _entity(request, request.query_params.get("entity"))
    results = configuration.status(module, entity.pk)
    return Response({"complete": all(r.ok for r in results if r.blocking),
                     "checks": [r.__dict__ for r in results]})


@api_view(["GET"])
def sequences_view(request, module: str):
    _module_or_404(module)
    entity = _entity(request, request.query_params.get("entity"))
    today = timezone.localdate()
    out = []
    for m in st._manifests():
        if m.name != module and m.parent != module:
            continue
        for sq in m.sequences:
            pattern = st.get_setting(module, sq["setting"], entity=entity)
            out.append({"name": sq["name"], "setting": sq["setting"], "pattern": pattern,
                        "reset": sq.get("reset", "yearly"), "gapless": bool(sq.get("gapless", True)),
                        "next": sequences.preview(name=f"{module}.{sq['name']}", pattern=pattern, entity=entity,
                                                  on=today, reset=sq.get("reset", "yearly"))})
    return Response(out)


# ── Transport (§3.9) ────────────────────────────────────────────────────────────────────────
def export_entity(entity: Entity) -> dict:
    """Entity-level parameters of every loaded module (values set here, not inherited ones)."""
    rows = SettingValue.objects.filter(level="entity", target_id=entity.pk).order_by("module", "key")
    out: dict = {"omni_config": EXPORT_VERSION, "entity": sequences.entity_code(entity), "settings": {}}
    for r in rows:
        out["settings"].setdefault(r.module, {})[r.key] = r.value
    return out


def import_entity(entity: Entity, data: dict, *, actor, dry_run: bool) -> list[dict]:
    """Apply an export; returns one line per parameter (ok / error). Dry run writes nothing."""
    if not isinstance(data, dict) or data.get("omni_config") != EXPORT_VERSION:
        raise ValidationError({"file": [_("This is not an Omni configuration export.")]})
    report: list[dict] = []
    sid = transaction.savepoint()
    try:
        for module, values in (data.get("settings") or {}).items():
            for key, value in (values or {}).items():
                line = {"module": module, "key": key, "ok": True, "error": ""}
                try:
                    st.set_setting(module, key, value, actor=actor, level="entity", target_id=entity.pk)
                except LookupError:
                    line.update(ok=False, error=_("Unknown parameter (module not installed?)."))
                except ValidationError as e:
                    line.update(ok=False, error=" ".join(m for msgs in e.message_dict.values() for m in msgs))
                except Exception as e:  # noqa: BLE001 — reported per line
                    line.update(ok=False, error=str(e))
                report.append(line)
    finally:
        if dry_run or not all(x["ok"] for x in report):
            transaction.savepoint_rollback(sid)
        else:
            transaction.savepoint_commit(sid)
    return report


class YamlParser(BaseParser):
    media_type = "application/yaml"

    def parse(self, stream, media_type=None, parser_context=None):
        try:
            return yaml.safe_load(stream.read().decode("utf-8")) or {}
        except yaml.YAMLError as e:
            raise ValidationError({"file": [_("Invalid YAML: %(e)s") % {"e": e}]}) from None


@api_view(["GET"])
def export_view(request):
    entity = _entity(request, request.query_params.get("entity"))
    body = yaml.safe_dump(export_entity(entity), allow_unicode=True, sort_keys=True)
    response = HttpResponse(body, content_type="application/yaml; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="omni-config-{sequences.entity_code(entity)}.yaml"'
    return response


@api_view(["POST"])
@parser_classes([YamlParser, JSONParser])
@transaction.atomic
def import_view(request):
    entity = _entity(request, request.query_params.get("entity"))
    dry_run = request.query_params.get("dry_run") in {"1", "true"}
    report = import_entity(entity, request.data, actor=request.user, dry_run=dry_run)
    return Response({"dry_run": dry_run, "applied": not dry_run and all(x["ok"] for x in report),
                     "lines": report})


ICON_STYLES = ("realistic", "flat", "pastel", "gradient", "duotone")


@api_view(["GET", "PUT"])
def icon_style_view(request):
    """Style of the application icons for the whole platform: anyone signed in reads it, only a super admin sets it.

    GET  /api/v1/config/icon-style      {style, can_edit}
    PUT  /api/v1/config/icon-style      {style}
    """
    can_edit = bool(getattr(request.user, "is_superuser", False))
    row = SettingValue.objects.filter(module="core", key="icon_style", level="organisation", target_id=0).first()
    if request.method == "PUT":
        if not can_edit:
            raise PermissionDenied(_("Only a super administrator can change the icon style."))
        style = str(request.data.get("style") or "")
        if style not in ICON_STYLES:
            raise ValidationError({"style": [_("Unknown icon style.")]})
        row, _created = SettingValue.objects.update_or_create(
            module="core", key="icon_style", level="organisation", target_id=0,
            defaults={"value": style, "updated_by": request.user})
    style = row.value if row and row.value in ICON_STYLES else "realistic"
    return Response({"style": style, "can_edit": can_edit})


HOME_VIEWS = ("category", "mosaic", "list", "alphabetical")


@api_view(["GET", "PUT"])
def home_view_view(request):
    """Display of the applications page, kept in the account of the person signed in.

    GET  /api/v1/config/home-view      {view}
    PUT  /api/v1/config/home-view      {view}
    """
    mine = {"module": "core", "key": "home_view", "level": "user", "target_id": request.user.pk}
    if request.method == "PUT":
        view = str(request.data.get("view") or "")
        if view not in HOME_VIEWS:
            raise ValidationError({"view": [_("Unknown display.")]})
        SettingValue.objects.update_or_create(**mine, defaults={"value": view, "updated_by": request.user})
    row = SettingValue.objects.filter(**mine).first()
    return Response({"view": row.value if row and row.value in HOME_VIEWS else "category"})
