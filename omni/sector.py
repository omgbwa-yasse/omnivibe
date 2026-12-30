"""Shared toolkit of the business modules (prerequisites 11, 17–20, 75, 76, 79 and the sector modules).

It keeps each module small and uniform:

* `SectorModel`  : entity-scoped base with an author, used by every business object;
* `money()`, `qty()`: decimal fields (never floats for amounts or quantities);
* `RuleError`    : a broken business rule, carries its code (RG..) and becomes a 422;
* `transition()` : the only way to change a state (closed list of origins, else InvalidTransition → 409);
* `assign_number()`: gapless numbering through the core sequences, inside the save transaction;
* `emit()`       : publishes a declared event after commit;
* `module_urls()`: one REST resource per model of the app (list, detail, create, update, delete)
                   plus the business actions `POST <prefix>/<model>/<pk>/<action>`;
* `register_admin()`: Django admin for every model of the app.
"""
from __future__ import annotations

import datetime as dt
import json
from collections.abc import Callable
from decimal import Decimal
from typing import Any

from django.apps import apps
from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.http import JsonResponse
from django.urls import path
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from omni.core.errors import InvalidTransition
from omni.core.models import EntityScopedModel
from omni.core.permissions import PermissionDenied, accessible_entities, ensure_perm, filter_queryset, has_perm
from omni.core.sequences import next_number
from omni.events import bus

ZERO = Decimal("0")


class RuleError(ValidationError):
    """A business rule refused the operation. `rule` is its code in the module's docs (RG..)."""

    def __init__(self, rule: str, message: str, field: str = "__all__"):
        super().__init__({field: [f"{rule} — {message}"]})
        self.rule = rule


class SectorModel(EntityScopedModel):
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="+", editable=False)

    class Meta:
        abstract = True

    LABEL_FIELDS = ("number", "name", "title", "code", "label", "event_name", "deceased_name", "vin", "tag", "seat",
                    "team", "item_type")

    def __str__(self) -> str:
        for f in self.LABEL_FIELDS:
            v = getattr(self, f, None)
            if v not in (None, "") and not isinstance(v, models.Model):
                return str(v)
        for f in self._meta.concrete_fields:          # first link to a labelled object (student, contact…)
            if (f.many_to_one or f.one_to_one) and f.name not in ("entity", "created_by"):
                rel = getattr(self, f.name, None)
                if rel is not None:
                    return f"{rel} #{self.pk}"
        return f"{self._meta.verbose_name} #{self.pk}"


def money(verbose: str = "", **kw) -> models.DecimalField:
    kw.setdefault("default", ZERO)
    return models.DecimalField(verbose, max_digits=14, decimal_places=2,
                               validators=[MinValueValidator(ZERO)], **kw)


def qty(verbose: str = "", **kw) -> models.DecimalField:
    kw.setdefault("default", ZERO)
    return models.DecimalField(verbose, max_digits=14, decimal_places=3, **kw)


def D(value: Any) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value or 0))


def cents(value: Decimal) -> Decimal:
    return D(value).quantize(Decimal("0.01"))


def transition(obj: models.Model, to: str, *, allowed: tuple[str, ...] | set[str], action: str,
               field: str = "state") -> None:
    current = getattr(obj, field)
    if current not in allowed:
        raise InvalidTransition(current, action)
    setattr(obj, field, to)


def assign_number(obj: models.Model, *, name: str, pattern: str, reset: str = "yearly",
                  on: dt.date | None = None, field: str = "number") -> str:
    """Gapless number from the core sequence; call inside the transaction that saves `obj`."""
    if getattr(obj, field):
        return getattr(obj, field)
    number = next_number(name=name, pattern=pattern, entity=obj.entity, on=on or timezone.localdate(),
                         reset=reset)
    setattr(obj, field, number)
    return number


def emit(event: str, obj: models.Model, **extra: Any) -> None:
    payload = {"id": obj.pk, "entity_id": getattr(obj, "entity_id", None), **extra}
    transaction.on_commit(lambda: bus.publish(event, payload))


# ── REST ──────────────────────────────────────────────────────────────────

def _jsonable(v: Any) -> Any:
    if isinstance(v, Decimal):
        return str(v)
    if hasattr(v, "isoformat"):
        return v.isoformat()
    if isinstance(v, (bytes, memoryview)):
        return None
    if hasattr(v, "hex") and not isinstance(v, (int, float, str)):
        return str(v)
    return v


def _slug(model: type[models.Model]) -> str:
    name = model.__name__
    out = "".join("-" + c.lower() if c.isupper() else c for c in name).lstrip("-")
    return out + ("es" if out.endswith(("s", "x", "ch")) else "s")


# Fields only services may change (state machine, numbering, computed amounts). A model can add its own
# with a `LOCKED = (...)` class attribute.
LOCKED = {"state", "status", "number", "paid", "total", "untaxed", "tax", "balance", "consumed", "result",
          "credits_earned", "deliberated", "published", "invoice", "invoice_id", "last_invoice", "last_invoice_id"}


def _guarded_resource_class():
    from omni.resource import Resource

    class GuardedResource(Resource):
        """Resource with rights: reading needs `<prefix>.view` (or `.manage`), writing `<prefix>.manage`,
        both per entity (filter_queryset). State, number and amounts are never writable here."""
        prefix: str = ""

        def _perm(self, request) -> str:
            return f"{self.prefix}.view" if request.method == "GET" else f"{self.prefix}.manage"

        def queryset(self, request):
            qs = super().queryset(request)
            readable = filter_queryset(qs, request.user, self._perm(request))
            if request.method == "GET":
                readable = readable | filter_queryset(qs, request.user, f"{self.prefix}.manage")
            return readable

        def _write(self, request, obj, created: bool):
            if created:
                try:
                    body = json.loads(request.body or "{}")
                except ValueError:
                    body = {}
                eid = (body.get("entity_id") if isinstance(body, dict) else None) or \
                    request.headers.get("X-Omni-Entity")
                if eid and not has_perm(request.user, f"{self.prefix}.manage", entity_id=int(eid)):
                    return JsonResponse({"message": "You do not have the right to do this.",
                                         "permission": f"{self.prefix}.manage"}, status=403)
            return super()._write(request, obj, created)

        def urls(self):
            from omni import collab
            from omni.api import _auth
            collab.ENDPOINTS[self.model._meta.label_lower] = self.endpoint
            return super().urls() + collab.urls(self.endpoint, self.queryset, _auth)

    return GuardedResource


def resource_for(model: type[models.Model], prefix: str):
    concrete = [f for f in model._meta.concrete_fields]
    locked = LOCKED | set(getattr(model, "LOCKED", ()))
    secret = set(getattr(model, "SECRET", ()))       # e.g. encrypted tokens: never sent, never filtered on
    concrete = [f for f in concrete if f.name not in secret]
    fields = [f.attname for f in concrete]
    writable = [f.attname for f in concrete
                if f.editable and not f.primary_key and f.name not in ("entity", "created_at", "updated_at")
                and f.name not in locked and f.attname not in locked]
    filters = {f.attname for f in concrete} | {f.name for f in concrete}
    fks = [f for f in concrete if (f.many_to_one or f.one_to_one) and f.name not in ("entity", "created_by")]
    extra = {"_label": str}
    for f in fks:
        extra[f"{f.name}_label"] = (lambda name: lambda o: str(getattr(o, name)) if getattr(o, name) else None)(f.name)
    r = _guarded_resource_class()(model=model, endpoint=f"{prefix}/{_slug(model)}", fields=fields,
                                  writable=writable, filters=filters, ordering="-pk", extra=extra,
                                  select_related=tuple(f.name for f in fks))
    r.prefix = prefix
    return r


def serialize(obj: models.Model) -> dict:
    secret = getattr(obj, "SECRET", ())
    return {f.attname: _jsonable(getattr(obj, f.attname)) for f in obj._meta.concrete_fields if f.name not in secret}


Action = tuple[type[models.Model], str, Callable[..., Any]]


def _action_view(model: type[models.Model], fn: Callable[..., Any], permission: str):
    from omni.api import _auth

    def view(request, pk: int):
        if denied := _auth(request):
            return denied
        if request.method != "POST":
            return JsonResponse({"message": "Method not allowed"}, status=405)
        try:
            obj = model.objects.filter(entity_id__in=accessible_entities(request.user).values("id")).get(pk=pk)
        except ObjectDoesNotExist:
            return JsonResponse({"message": "Not found"}, status=404)
        try:
            body = json.loads(request.body or "{}")
            if not isinstance(body, dict):
                raise ValueError
        except ValueError:
            return JsonResponse({"message": "Expected a JSON object"}, status=400)
        try:
            ensure_perm(request.user, permission, entity_id=obj.entity_id)
            with transaction.atomic():
                result = fn(obj, actor=request.user, **body)
        except PermissionDenied as e:
            return JsonResponse({"message": "You do not have the right to do this.",
                                 "permission": e.permission}, status=403)
        except InvalidTransition as e:
            return JsonResponse({"message": str(e), "action": e.action, "state": e.current}, status=409)
        except ValidationError as e:
            errors = e.message_dict if hasattr(e, "error_dict") else {"__all__": e.messages}
            return JsonResponse({"message": "Invalid data", "errors": errors}, status=422)
        except TypeError as e:
            return JsonResponse({"message": f"Invalid parameters: {e}"}, status=400)
        if isinstance(result, models.Model):
            return JsonResponse(serialize(result))
        return JsonResponse({"result": _jsonable(result) if not isinstance(result, (dict, list)) else result},
                            json_dumps_params={"default": _jsonable})
    return csrf_exempt(view)


def module_urls(app_label: str, prefix: str, actions: list[Action] = ()) -> list:
    """Resources for every model of `app_label`, and `POST <prefix>/<model>/<pk>/<action>`.

    An action function receives `(obj, actor=user, **json_body)`; it needs `<prefix>.operate`
    (the module's operator right, see its manifest). Resources need `<prefix>.view` / `<prefix>.manage`."""
    SECTOR[prefix] = {"app_label": app_label, "actions": list(actions)}
    patterns = [path(f"{prefix}/_schema", csrf_exempt(_schema_view(prefix))),
                path(f"{prefix}/_dashboard", csrf_exempt(_dashboard_view(prefix)))]
    for model in apps.get_app_config(app_label).get_models():
        patterns += resource_for(model, prefix).urls()
    for model, name, fn in actions:
        patterns.append(path(f"{prefix}/{_slug(model)}/<int:pk>/{name}",
                             _action_view(model, fn, f"{prefix}.operate")))
    return patterns


def register_admin(app_label: str) -> None:
    from django.contrib import admin

    for model in apps.get_app_config(app_label).get_models():
        if not admin.site.is_registered(model):
            admin.site.register(model)


# ── Schema of a module, read by the generic web screens (frontend/src/app/apps) ─────────────────

SECTOR: dict[str, dict] = {}

# Common objects of other modules that sector objects point to: endpoint and the field to display.
EXTERNAL = {
    "omni_contacts.contact": ("contacts", "name"),
    "omni_products.product": ("products/items", "name"),
}

_TYPES = {
    "CharField": "text", "SlugField": "text", "TextField": "textarea", "EmailField": "email", "URLField": "url",
    "IntegerField": "integer", "PositiveIntegerField": "integer", "PositiveSmallIntegerField": "integer",
    "BigIntegerField": "integer", "DecimalField": "decimal", "FloatField": "decimal", "BooleanField": "boolean",
    "DateField": "date", "DateTimeField": "datetime", "TimeField": "time", "JSONField": "json",
    "UUIDField": "text", "BigAutoField": "integer", "AutoField": "integer",
}


# JSON list fields holding short words (entered as tags on screen).
WORD_LISTS = {"tags", "keywords", "labels", "skills", "languages", "aliases", "topics", "interests",
              "hobbies", "specialties", "specialities", "allergies", "certifications", "badges"}


def _related(f, prefix: str) -> dict | None:
    rel = f.related_model
    key = rel._meta.label_lower
    if key in EXTERNAL:
        endpoint, label = EXTERNAL[key]
        return {"endpoint": endpoint, "label_field": label}
    for pfx, info in SECTOR.items():
        if rel._meta.app_label == info["app_label"]:
            return {"endpoint": f"{pfx}/{_slug(rel)}", "label_field": "_label", "module": pfx}
    return None


def _param_type(annotation: Any, default: Any) -> str:
    text = str(annotation).lower()
    for word, kind in (("bool", "boolean"), ("int", "integer"), ("dt.date", "date"), ("date", "date"),
                       ("dict", "json"), ("list", "json"), ("decimal", "decimal")):
        if word in text:
            return kind
    if isinstance(default, bool):
        return "boolean"
    if isinstance(default, int):
        return "integer"
    if isinstance(default, (dict, list, tuple)):
        return "json"
    return "text"


def _action_params(fn: Callable[..., Any]) -> tuple[list[dict], bool]:
    import inspect

    params, free = [], False
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return params, True
    for i, (name, prm) in enumerate(sig.parameters.items()):
        if i == 0 or name == "actor":
            continue
        if prm.kind == prm.VAR_KEYWORD:
            free = True
            continue
        if prm.kind == prm.VAR_POSITIONAL:
            continue
        default = None if prm.default is prm.empty else prm.default
        params.append({"name": name, "type": _param_type(prm.annotation, default),
                       "required": prm.default is prm.empty,
                       "default": _jsonable(default) if not isinstance(default, (tuple, set)) else list(default)})
    return params, free


def describe(prefix: str, lang: str = "fr") -> dict:
    from omni.sector_i18n import fr, fr_plural

    info = SECTOR[prefix]
    cfg = apps.get_app_config(info["app_label"])
    tr = fr if lang == "fr" else str
    resources = []
    for model in cfg.get_models():
        locked = LOCKED | set(getattr(model, "LOCKED", ()))
        fields = []
        for f in model._meta.concrete_fields:
            if f.name in ("entity", "created_by") or f.name in getattr(model, "SECRET", ()):
                continue
            kind = "relation" if (f.many_to_one or f.one_to_one) else _TYPES.get(f.get_internal_type(), "text")
            item = {"name": f.attname, "field": f.name, "label": tr(str(f.verbose_name)), "type": kind,
                    "required": not (f.blank or f.null or f.has_default()) and not f.primary_key,
                    "writable": f.editable and not f.primary_key and f.name not in ("created_at", "updated_at")
                    and f.name not in locked and f.attname not in locked,
                    "help": tr(str(f.help_text)) if f.help_text else ""}
            if f.choices:
                item["type"] = "choice"
                item["choices"] = [{"value": v, "label": tr(str(lbl))} for v, lbl in f.choices]
            if f.many_to_one or f.one_to_one:
                item["related"] = _related(f, prefix)
            if kind == "json" and f.default is list and f.name.split("_")[-1] in WORD_LISTS:
                item["list"] = True  # list of short words: typed as tags, not as JSON
            if f.has_default() and not callable(f.default):
                item["default"] = _jsonable(f.default)
            fields.append(item)
        children = [{"endpoint": f"{prefix}/{_slug(r.related_model)}", "fk": r.field.attname,
                     "label": tr(str(r.related_model._meta.verbose_name_plural))
                     if lang != "fr" else fr_plural(str(r.related_model._meta.verbose_name))}
                    for r in model._meta.related_objects
                    if r.one_to_many and r.related_model._meta.app_label == info["app_label"]]
        actions = []
        for m, name, fn in info["actions"]:
            if m is model:
                params, free = _action_params(fn)
                actions.append({"name": name, "params": params, "free": free})
        verbose = str(model._meta.verbose_name)
        resources.append({"model": model.__name__, "endpoint": f"{prefix}/{_slug(model)}",
                          "slug": _slug(model), "label": tr(verbose),
                          "label_plural": fr_plural(verbose) if lang == "fr" else str(model._meta.verbose_name_plural),
                          "icon": getattr(model, "omni_icon", ""), "short": getattr(model, "omni_short", ""),
                          "fields": fields, "children": children, "actions": actions,
                          "has_state": any(f["field"] in ("state", "status") for f in fields)})
    manifest = getattr(cfg, "manifest", None)
    return {"module": prefix, "number": getattr(manifest, "number", None),
            "label": getattr(manifest, "label", prefix), "resources": resources}


def _schema_view(prefix: str):
    from omni.api import _auth

    def view(request):
        if denied := _auth(request):
            return denied
        perms = [f"{prefix}.{p}" for p in ("view", "manage", "operate")]
        allowed = {p: any(has_perm(request.user, p, entity_id=e)
                          for e in accessible_entities(request.user).values_list("id", flat=True)) for p in perms}
        if not any(allowed.values()):
            return JsonResponse({"message": "You do not have the right to do this.",
                                 "permission": f"{prefix}.view"}, status=403)
        lang = (request.headers.get("Accept-Language") or "fr")[:2]
        data = describe(prefix, lang)
        data["rights"] = {p.split(".")[1]: v for p, v in allowed.items()}
        return JsonResponse(data, json_dumps_params={"default": _jsonable})
    return view


# ── Dashboard of a sector module (same answer as omni.vertical's: indicators + records per state) ─────

def sector_dashboard(prefix: str, entity_id: int) -> dict:
    """Indicators declared with omni.vertical.dashboard() in the module's dashboard.py, and the number of
    records in each state of every model that has a `state` or `status` field with choices."""
    from omni.sector_i18n import fr, fr_plural
    from omni.vertical import DASHBOARDS

    kpis = []
    for k in DASHBOARDS.get(prefix, []):
        value = k.fn(entity_id)
        kpis.append({"key": k.key, "label": k.label, "kind": k.kind, "hint": k.hint, "tone": k.tone,
                     "value": str(value if value is not None else 0)})
    states = []
    for model in apps.get_app_config(SECTOR.get(prefix, {}).get("app_label", f"omni_{prefix}")).get_models():
        field = next((f for f in model._meta.concrete_fields if f.name in ("state", "status") and f.choices), None)
        if field is None:
            continue
        qs = model.objects.filter(entity_id=entity_id)
        counts = dict(qs.values_list(field.name).annotate(n=models.Count("pk")))
        if not counts:
            continue
        states.append({"endpoint": f"{prefix}/{_slug(model)}", "slug": _slug(model),
                       "label": fr_plural(str(model._meta.verbose_name)),
                       "counts": [{"value": v, "label": fr(str(lbl)), "count": counts[v]}
                                  for v, lbl in field.choices if counts.get(v)]})
    return {"module": prefix, "entity": entity_id, "kpis": kpis, "states": states}


def _dashboard_view(prefix: str):
    from omni.api import _auth

    def view(request):
        if denied := _auth(request):
            return denied
        try:
            entity_id = int(request.GET.get("entity", ""))
        except ValueError:
            return JsonResponse({"message": "entity is required."}, status=400)
        if not (accessible_entities(request.user).filter(pk=entity_id).exists()
                and any(has_perm(request.user, f"{prefix}.{p}", entity_id=entity_id) for p in ("view", "manage"))):
            return JsonResponse({"message": "You do not have the right to do this.",
                                 "permission": f"{prefix}.view"}, status=403)
        return JsonResponse(sector_dashboard(prefix, entity_id), json_dumps_params={"default": _jsonable})
    return view
