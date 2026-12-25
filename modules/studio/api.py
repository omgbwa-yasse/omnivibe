"""Thin API of module 81: design, records, packages."""
from __future__ import annotations

import json

from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from omni.core.audit import history
from omni.core.permissions import accessible_entities, has_perm
from omni.core.serializers import HistorySerializer

from . import services as svc
from .models import FieldDefinition, ObjectDefinition, RuleDefinition, StudioModule, StudioPackage, StudioRecord


def _entity(request, raw) -> int:
    try:
        entity_id = int(raw)
    except (TypeError, ValueError):
        raise serializers.ValidationError({"entity": ["Required."]}) from None
    if not accessible_entities(request.user).filter(pk=entity_id).exists():
        raise NotFound()
    return entity_id


def _module(request, code: str, entity_id: int | None = None) -> StudioModule:
    entity_id = entity_id or _entity(request, request.query_params.get("entity") or request.data.get("entity"))
    return get_object_or_404(StudioModule, entity_id=entity_id, code=code)


def _field(f: FieldDefinition) -> dict:
    return {k: getattr(f, k) for k in ("id", "code", "label", "type", "required", "default", "choices", "target",
                                       "formula", "searchable", "is_personal", "show_in_list", "is_archived")}


def _object(o: ObjectDefinition, user) -> dict:
    return {"id": o.pk, "code": o.code, "name": o.name, "name_plural": o.name_plural, "extends": o.extends,
            "title_field": o.title_field, "number_prefix": o.number_prefix,
            "fields": [_field(f) for f in o.fields.all()],
            "rules": [{"id": r.pk, "name": r.name, "trigger": r.trigger, "condition": r.condition,
                       "actions": r.actions, "is_active": r.is_active} for r in o.rules.all()],
            "can": [a for a in svc.ACTIONS if has_perm(user, o.perm(a), entity_id=o.module.entity_id)]}


def _module_out(m: StudioModule, user, full: bool = False) -> dict:
    out = {"id": m.pk, "code": m.code, "name": m.name, "description": m.description, "icon": m.icon,
           "version": m.version, "license": m.license, "origin": m.origin, "author": m.author,
           "editable": m.origin == StudioModule.Origin.LOCAL and has_perm(user, svc.DESIGN, entity_id=m.entity_id)}
    if full:
        out["objects"] = [_object(o, user) for o in m.object_defs.prefetch_related("fields", "rules")]
        out["packages"] = [_package(p) for p in m.packages.all()]
    return out


def _package(p: StudioPackage) -> dict:
    return {"id": p.pk, "code": p.code, "name": p.name, "version": p.version, "license": p.license,
            "status": p.status, "fingerprint": p.fingerprint[:16], "notes": p.notes,
            "review_comment": p.review_comment, "installs": p.installs, "created_at": p.created_at}


@api_view(["GET", "POST"])
def modules(request):
    entity_id = _entity(request, request.query_params.get("entity") or request.data.get("entity"))
    if request.method == "POST":
        d = request.data
        m = svc.create_module(actor=request.user, entity_id=entity_id, code=str(d.get("code", "")),
                              name=str(d.get("name", "")), description=str(d.get("description", "")))
        return Response(_module_out(m, request.user, True), status=201)
    return Response({"can_design": has_perm(request.user, svc.DESIGN, entity_id=entity_id),
                     "native_objects": NATIVE,
                     "modules": [_module_out(m, request.user) for m in StudioModule.objects.filter(
                         entity_id=entity_id, is_active=True)]})


NATIVE = [{"path": "omni_contacts.contact", "label": "Contacts"},
          {"path": "omni_products.product", "label": "Articles et services"},
          {"path": "omni_tasks.task", "label": "Tâches"},
          {"path": "omni_correspondence.mail", "label": "Courriers"},
          {"path": "omni_archives.document", "label": "Documents d'archives"}]


@api_view(["GET"])
def module_detail(request, code: str):
    return Response(_module_out(_module(request, code), request.user, True))


@api_view(["POST"])
def save_object(request, code: str):
    m = _module(request, code)
    d = request.data
    obj = m.object_defs.filter(pk=d.get("id")).first() if d.get("id") else None
    svc.save_object(actor=request.user, module=m, code=str(d.get("code", "")), name=str(d.get("name", "")),
                    name_plural=str(d.get("name_plural", "")), extends=str(d.get("extends", "")),
                    title_field=str(d.get("title_field", "")), number_prefix=str(d.get("number_prefix", "")),
                    obj=obj)
    return Response(_module_out(m, request.user, True))


@api_view(["POST"])
def save_field(request, code: str, obj: str):
    m = _module(request, code)
    o = get_object_or_404(ObjectDefinition, module=m, code=obj)
    d = request.data
    field = o.fields.filter(pk=d.get("id")).first() if d.get("id") else None
    if d.get("archive") and field:
        svc.archive_field(actor=request.user, field=field)
    else:
        choices = d.get("choices") or []
        if isinstance(choices, str):
            choices = [c.strip() for c in choices.split("\n") if c.strip()]
        svc.save_field(actor=request.user, obj=o, code=str(d.get("code", "")), label=str(d.get("label", "")),
                       type=str(d.get("type", "")), required=bool(d.get("required")), choices=choices,
                       target=str(d.get("target", "")), formula=str(d.get("formula", "")),
                       searchable=bool(d.get("searchable")), is_personal=bool(d.get("is_personal")),
                       show_in_list=d.get("show_in_list", True) is not False, field=field)
    return Response(_module_out(m, request.user, True))


@api_view(["POST"])
def save_rule(request, code: str, obj: str):
    m = _module(request, code)
    o = get_object_or_404(ObjectDefinition, module=m, code=obj)
    d = request.data
    actions = d.get("actions") or []
    if isinstance(actions, str):
        try:
            actions = json.loads(actions)
        except ValueError:
            raise serializers.ValidationError({"actions": ["JSON"]}) from None
    rule = RuleDefinition.objects.filter(object=o, pk=d.get("id")).first() if d.get("id") else None
    svc.save_rule(actor=request.user, obj=o, name=str(d.get("name", "")), trigger=str(d.get("trigger", "save")),
                  condition=str(d.get("condition", "")), actions=actions, rule=rule)
    return Response(_module_out(m, request.user, True))


@api_view(["GET", "POST"])
def records(request, code: str, obj: str):
    m = _module(request, code)
    o = get_object_or_404(ObjectDefinition.objects.prefetch_related("fields"), module=m, code=obj)
    if request.method == "POST":
        r = svc.create_record(actor=request.user, obj=o, entity_id=m.entity_id, data=request.data.get("data") or {},
                              parent_id=str(request.data.get("parent_id", "")))
        return Response(svc.serialize_record(request.user, r), status=201)
    qs = svc.visible_records(request.user, o)
    if request.query_params.get("parent"):
        qs = qs.filter(parent_id=request.query_params["parent"])
    cache: dict = {}
    if request.query_params.get("picker"):
        return Response(_picker_page(request, o, qs, cache))
    return Response({"object": _object(o, request.user),
                     "records": [svc.serialize_record(request.user, r, cache) for r in qs[:200]]})


def _picker_page(request, o, qs, cache: dict) -> dict:
    """Universal picker of a link field: `q` (title, number), `starts` (A-Z on the title), limit/offset."""
    import unicodedata

    def fold(s: str) -> str:
        return unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()

    q = fold(request.query_params.get("q", "").strip())
    starts = fold(request.query_params.get("starts", "").strip()[:1])
    rows = [svc.serialize_record(request.user, r, cache) for r in qs.order_by("-pk")[:5000]]
    rows = [{"id": r["id"], "_label": str(r["title"])} for r in rows
            if (not q or q in fold(f"{r['title']} {r['number'] or ''}"))
            and (not starts or fold(str(r["title"])).startswith(starts))]
    rows.sort(key=lambda r: fold(r["_label"]))
    limit = min(int(request.query_params.get("limit", 12) or 12), 200)
    offset = max(int(request.query_params.get("offset", 0) or 0), 0)
    return {"data": rows[offset:offset + limit], "total": len(rows), "limit": limit, "offset": offset}


@api_view(["GET", "PATCH", "DELETE"])
def record_detail(request, pk: int):
    r = get_object_or_404(StudioRecord.objects.select_related("object__module"), pk=pk,
                          entity__in=accessible_entities(request.user))
    if not svc.visible_records(request.user, r.object).filter(pk=r.pk).exists():
        raise NotFound()
    if request.method == "PATCH":
        r = svc.update_record(actor=request.user, record=r, data=request.data.get("data") or {})
    elif request.method == "DELETE":
        svc.archive_record(actor=request.user, record=r)
        return Response(status=204)
    return Response({**svc.serialize_record(request.user, r),
                     "history": HistorySerializer(history(r), many=True).data})


@api_view(["POST"])
def package(request, code: str):
    m = _module(request, code)
    d = request.data
    pkg = svc.package(actor=request.user, module=m, version=str(d.get("version", "")),
                      license=str(d.get("license", "")), notes=str(d.get("notes", "")))
    return Response(_package(pkg), status=201)


@api_view(["GET"])
def package_download(request, pk: int):
    pkg = get_object_or_404(StudioPackage, pk=pk)
    if pkg.status != StudioPackage.Status.PUBLISHED and not (
            pkg.module and has_perm(request.user, svc.PUBLISH, entity_id=pkg.module.entity_id)):
        raise NotFound()
    response = Response(pkg.content)
    response["Content-Disposition"] = f'attachment; filename="{pkg.code}-{pkg.version}.omnipkg.json"'
    return response


@api_view(["POST"])
def package_action(request, pk: int):
    pkg = get_object_or_404(StudioPackage, pk=pk)
    action = str(request.data.get("action", ""))
    if action == "submit":
        svc.submit(actor=request.user, pkg=pkg)
    elif action in {"approve", "reject"}:
        svc.moderate(actor=request.user, pkg=pkg, approve=action == "approve",
                     comment=str(request.data.get("comment", "")))
    else:
        raise serializers.ValidationError({"action": ["Unknown."]})
    return Response(_package(pkg))


@api_view(["GET"])
def marketplace(request):
    """Published packages (and, for moderators, the review queue)."""
    published = StudioPackage.objects.filter(status=StudioPackage.Status.PUBLISHED)
    out = {"published": [_package(p) | {"description": (p.content.get("payload", {}).get("module", {}) or {}).get(
        "description", "")} for p in published]}
    if request.user.is_superuser:
        out["review"] = [_package(p) for p in StudioPackage.objects.filter(status=StudioPackage.Status.SUBMITTED)]
    return Response(out)


@api_view(["POST"])
def install(request):
    entity_id = _entity(request, request.data.get("entity"))
    document = request.data.get("document")
    if document is None and request.data.get("package"):
        pkg = get_object_or_404(StudioPackage, pk=request.data["package"], status=StudioPackage.Status.PUBLISHED)
        document = pkg.content
    if isinstance(document, str):
        try:
            document = json.loads(document)
        except ValueError:
            raise serializers.ValidationError({"package": ["Invalid file."]}) from None
    m = svc.install(actor=request.user, entity_id=entity_id, document=document or {})
    return Response(_module_out(m, request.user, True), status=201)


@api_view(["POST"])
def duplicate(request, code: str):
    m = _module(request, code)
    copy = svc.duplicate(actor=request.user, module=m, code=str(request.data.get("new_code", "")),
                         name=str(request.data.get("name", "")))
    return Response(_module_out(copy, request.user, True), status=201)
