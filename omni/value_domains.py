"""Central registry of the value domains (reference lists) of every application.

The lists stay in their module (real foreign keys, "in use" protection, specific fields); this registry only
finds them and exposes one generic API, shown in Settings -> Value domains.

A list is found automatically when its model derives from a reference base (OmniReferenceModel, VReference,
the ReferenceModel of the HR modules). A module can add others with `register_domain(Model, group=...)`.
The free domains (core ValueDomain: closed lists without a table, used by the archives metadata and by any
module for its configurable fields) appear too, under their `module`, one list per domain.

    GET    value-domains?entity=                          modules -> lists (key, label, count)
    POST   value-domains  {entity_id, module, name, code?}   new free domain of a module
    GET    value-domains/<key>/values?entity=             values of one list
    POST   value-domains/<key>/values  {entity_id, code, label, order}
    PATCH  value-domains/<key>/values/<id>  {label, order, is_active}
    DELETE value-domains/<key>/values/<id>                refused when the value is in use: deactivate it
"""
from __future__ import annotations

import json

from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import IntegrityError, models, transaction
from django.db.models import ProtectedError
from django.http import JsonResponse
from django.urls import path
from django.utils.text import slugify
from django.utils.translation import gettext as _
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.models import DomainValue, ValueDomain
from omni.core.permissions import accessible_entities

BASES = {"OmniReferenceModel", "VReference", "ReferenceModel"}
_EXTRA: dict[str, str] = {}          # "app_label.Model" -> group
DOMAIN_PREFIX = "domain-"


def register_domain(model, group: str = "") -> None:
    """Add a list whose model does not derive from a reference base."""
    _EXTRA[model._meta.label] = group


def _is_list(model) -> bool:
    if model._meta.abstract or model._meta.proxy:
        return False
    if model._meta.label in _EXTRA:
        return True
    names = {f.name for f in model._meta.get_fields()}
    return (any(b.__name__ in BASES for b in model.__mro__[1:]) and {"code", "entity", "is_active"} <= names
            and bool(names & {"name", "labels", "label"}))


def _module_of(model) -> str:
    return model._meta.app_config.name.split(".")[-1]


def lists() -> dict[str, type[models.Model]]:
    return {m._meta.label: m for m in apps.get_models() if _is_list(m)}


def _label_field(model) -> str:
    names = {f.name for f in model._meta.get_fields()}
    return "name" if "name" in names else "label" if "label" in names else "labels"


def _value(obj, lang: str) -> dict:
    lf = _label_field(type(obj))
    raw = getattr(obj, lf)
    label = (raw.get(lang) or raw.get("fr") or next(iter(raw.values()), obj.code)) if isinstance(raw, dict) else raw
    return {"id": str(obj.pk), "code": obj.code, "label": label, "order": getattr(obj, "order", 0),
            "is_active": obj.is_active, "is_system": bool(getattr(obj, "is_system", False))}


def _body(request) -> dict:
    try:
        data = json.loads(request.body or "{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _can_edit(user, entity_id: int) -> bool:
    from omni.core.permissions import has_perm
    return bool(getattr(user, "is_superuser", False)
                or has_perm(user, "organizations.manage_structure", entity_id=entity_id))


def _entity(request, eid):
    try:
        eid = int(eid)
    except (TypeError, ValueError):
        return None, JsonResponse({"message": "entity is required"}, status=400)
    if not accessible_entities(request.user).filter(pk=eid).exists():
        return None, JsonResponse({"message": "Not found"}, status=404)
    if request.method != "GET" and not _can_edit(request.user, eid):
        return None, JsonResponse({"message": _("You do not have the right to do this.")}, status=403)
    return eid, None


def _resolve(key: str, eid: int):
    """(queryset of the values, factory of a new value) for a list key, or (None, None)."""
    if key.startswith(DOMAIN_PREFIX):
        pk = key[len(DOMAIN_PREFIX):]
        domain = ValueDomain.objects.filter(entity_id=eid, pk=pk).first() if pk.isdigit() else None
        if not domain:
            return None, None
        return domain.values.all(), lambda: DomainValue(domain=domain)
    model = lists().get(key)
    if not model:
        return None, None
    return model._default_manager.filter(entity_id=eid), lambda: model(entity_id=eid)


@csrf_exempt
def index(request):
    if denied := _auth(request):
        return denied
    body = _body(request) if request.method == "POST" else {}
    eid, denied = _entity(request, request.GET.get("entity") or body.get("entity_id"))
    if denied:
        return denied
    groups: dict[str, list] = {}
    for key, model in sorted(lists().items()):
        groups.setdefault(_module_of(model), []).append({
            "key": key, "label": str(model._meta.verbose_name_plural).capitalize(), "group": _EXTRA.get(key, ""),
            "count": model._default_manager.filter(entity_id=eid).count()})
    if request.method == "POST":
        return _new_domain(request, eid, body)
    for d in ValueDomain.objects.filter(entity_id=eid).annotate(n=models.Count("values")).order_by("name"):
        groups.setdefault(d.module, []).append({
            "key": f"{DOMAIN_PREFIX}{d.pk}", "label": d.name, "group": _("Free domains"), "count": d.n})
    return JsonResponse({"can_edit": _can_edit(request.user, eid), "data": [
        {"module": m, "lists": sorted(ls, key=lambda x: (x["group"], x["label"]))}
        for m, ls in sorted(groups.items())]})


def _new_domain(request, eid: int, body: dict) -> JsonResponse:
    """A free domain for any module: a closed list without a table of its own (configurable fields)."""
    module, name = str(body.get("module", "")).strip(), str(body.get("name", "")).strip()
    code = slugify(body.get("code") or name).upper().replace("-", "_")
    errors = {k: [_("Required.")] for k, v in (("module", module), ("name", name)) if not v}
    if module and not any(c.name.split(".")[-1] == module for c in apps.get_app_configs()):
        errors["module"] = [_("Unknown module.")]
    if errors:
        return JsonResponse({"message": next(iter(errors.values()))[0], "errors": errors}, status=400)
    if ValueDomain.objects.filter(entity_id=eid, code=code).exists():
        return JsonResponse({"message": _("This code already exists."),
                             "errors": {"code": [_("This code already exists.")]}}, status=400)
    d = ValueDomain.objects.create(entity_id=eid, module=module, code=code, name=name,
                                   description=str(body.get("description", "")))
    return JsonResponse({"key": f"{DOMAIN_PREFIX}{d.pk}", "label": d.name, "module": d.module}, status=201)


def _apply(obj, body: dict, lang: str) -> None:
    if "code" in body and obj._state.adding:
        obj.code = str(body["code"]).strip()
    if "label" in body:
        lf = _label_field(type(obj))
        text = str(body["label"]).strip()
        if lf == "labels":
            obj.labels = {**(obj.labels or {}), lang: text}
        else:
            setattr(obj, lf, text)
    if "order" in body and hasattr(obj, "order"):
        try:
            obj.order = max(0, int(body["order"]))
        except (TypeError, ValueError):
            pass
    if "is_active" in body:
        obj.is_active = bool(body["is_active"])


def _save(request, obj, body: dict, lang: str) -> JsonResponse:
    _apply(obj, body, lang)
    if not obj.code:
        return JsonResponse({"message": _("Give a code."), "errors": {"code": [_("Required.")]}}, status=400)
    for f in ("created_by", "updated_by"):
        if hasattr(obj, f"{f}_id") and (f == "updated_by" or obj._state.adding):
            setattr(obj, f, request.user)
    try:
        obj.full_clean(exclude=[f.name for f in obj._meta.fields if f.name in ("entity", "domain", "created_by",
                                                                                 "updated_by")])
        with transaction.atomic():
            obj.save()
    except ValidationError as e:
        errors = getattr(e, "message_dict", {"__all__": e.messages})
        return JsonResponse({"message": next(iter(errors.values()))[0], "errors": errors}, status=400)
    except IntegrityError:
        return JsonResponse({"message": _("This code already exists."),
                             "errors": {"code": [_("This code already exists.")]}}, status=400)
    return JsonResponse(_value(obj, lang), status=201 if request.method == "POST" else 200)


def _lang(request) -> str:
    return (getattr(request, "LANGUAGE_CODE", None) or "fr")[:2]


@csrf_exempt
def values(request, key: str):
    if denied := _auth(request):
        return denied
    body = _body(request) if request.method == "POST" else {}
    eid, denied = _entity(request, request.GET.get("entity") or body.get("entity_id"))
    if denied:
        return denied
    qs, new = _resolve(key, eid)
    if qs is None:
        return JsonResponse({"message": "Not found"}, status=404)
    lang = _lang(request)
    if request.method == "POST":
        return _save(request, new(), body, lang)
    rows = qs.order_by(*(["order"] if hasattr(qs.model, "order") else []), "code")
    return JsonResponse({"data": [_value(o, lang) for o in rows]})


@csrf_exempt
def value(request, key: str, pk: str):
    if denied := _auth(request):
        return denied
    eid, denied = _entity(request, request.GET.get("entity"))
    if denied:
        return denied
    qs, _new = _resolve(key, eid)
    obj = qs.filter(pk=pk).first() if qs is not None else None
    if obj is None:
        return JsonResponse({"message": "Not found"}, status=404)
    if request.method == "PATCH":
        return _save(request, obj, _body(request), _lang(request))
    if request.method == "DELETE":
        if getattr(obj, "is_system", False):
            return JsonResponse({"message": _("A delivered value cannot be deleted: deactivate it.")}, status=400)
        try:
            with transaction.atomic():
                obj.delete()
        except (ProtectedError, ValidationError):
            return JsonResponse({"message": _("This value is in use: deactivate it instead of deleting it.")},
                                status=400)
        return JsonResponse({}, status=204)
    return JsonResponse({"message": "Method not allowed"}, status=405)


urlpatterns = [
    path("value-domains", index),
    path("value-domains/<str:key>/values", values),
    path("value-domains/<str:key>/values/<str:pk>", value),
]
