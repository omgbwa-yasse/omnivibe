"""Shared kit of the business (vertical) modules: one way to declare models, state machines,
numbering, idempotent defaults and permission-checked REST resources.

A module built on the kit declares, in its `workflows.py`, one `Workflow` per object with a life
cycle (docs/05-etats.md), and in its `urls.py` one `VResource` per object. Business rules stay in
the module's `services.py`: the kit only carries the patterns every module repeats
(omni-module-builder annex: T1 type, T4 traced movement, T6 deletion guard, T10 isolation,
T11 idempotent defaults).
"""
from __future__ import annotations

import datetime as dt
import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from dataclasses import field as dfield
from decimal import Decimal
from typing import Any

from django.apps import apps
from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.db import models, transaction
from django.dispatch import Signal
from django.http import JsonResponse
from django.urls import path
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as _l
from django.views.decorators.csrf import csrf_exempt

from omni.core import audit, sequences
from omni.core.errors import InvalidTransition
from omni.core.models import Entity, EntityScopedModel
from omni.core.permissions import PermissionDenied, accessible_entities, ensure_perm, has_perm
from omni.core.settings import get_setting
from omni.events import bus
from omni.resource import Resource, _json_value

# ── Models ────────────────────────────────────────────────────────────────────────────────────


class VModel(EntityScopedModel):
    """Base business object: entity isolation, authors, archive instead of delete (T6, T10)."""
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="+", editable=False)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="+", editable=False)
    archived_at = models.DateTimeField(_l("archived at"), null=True, blank=True, editable=False)

    class Meta:
        abstract = True

    FINAL: tuple[str, ...] = ()   # final states of the life cycle (locked, archivable)

    @property
    def is_archived(self) -> bool:
        return self.archived_at is not None

    @property
    def is_final(self) -> bool:
        return bool(self.FINAL) and getattr(self, "status", None) in self.FINAL


class VReference(VModel):
    """Reference list value (§3.2): code, label, order, active; archived, never deleted once used."""
    code = models.SlugField(_l("code"), max_length=40)
    name = models.CharField(_l("name"), max_length=150)
    order = models.PositiveIntegerField(_l("order"), default=0)
    is_active = models.BooleanField(_l("active"), default=True)
    is_system = models.BooleanField(_l("system"), default=False, editable=False)

    class Meta:
        abstract = True
        ordering = ["order", "name"]

    def __str__(self) -> str:
        return self.name


def money(verbose: str, **kw) -> models.DecimalField:
    """Amount field: Decimal, never float (§8 Models)."""
    if not kw.get("null"):
        kw.setdefault("default", Decimal("0"))
    return models.DecimalField(_l(verbose), max_digits=16, decimal_places=2, **kw)


def currency() -> models.CharField:
    return models.CharField(_l("currency"), max_length=3, default="XAF")


def unique_code(model_name: str, field_name: str = "code") -> models.UniqueConstraint:
    return models.UniqueConstraint(fields=["entity", field_name], name=f"uniq_{model_name}_{field_name}")


# ── Errors ────────────────────────────────────────────────────────────────────────────────────


class BusinessRuleError(ValidationError):
    """A business rule refused the operation; carries the rule code (RGxx) for traceability."""

    def __init__(self, code: str, message: str, field_name: str = "__all__"):
        super().__init__({field_name: [f"[{code}] {message}"]})
        self.rule = code


# ── Events ────────────────────────────────────────────────────────────────────────────────────


EVENTS: dict[str, set[str]] = {}


def declare(module: str, events: Iterable[str]) -> None:
    """Declare events on the bus (and remember them for the manifest contract test)."""
    events = sorted(set(events))
    bus.declare(module, events)
    EVENTS.setdefault(module, set()).update(events)


def emit(event: str, payload: dict) -> None:
    """Publish after commit: subscribers never see a rolled-back object."""
    transaction.on_commit(lambda: bus.publish(event, payload))


def payload(obj: models.Model, actor=None, **extra) -> dict:
    data = {"id": obj.pk, "entity_id": getattr(obj, "entity_id", None), "actor_id": getattr(actor, "id", None)}
    for f in ("number", "code", "status"):
        if hasattr(obj, f):
            data[f] = getattr(obj, f)
    data.update(extra)
    return data


# ── State machine ─────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class T:
    """One transition: allowed sources → target, permission action, event, stamped date field."""
    sources: tuple[str, ...]
    target: str
    perm: str
    event: str | None = None
    stamp: str | None = None
    reason: bool = False          # a non-empty "reason" is required and stored in `reason_field`
    reason_field: str = "status_reason"


@dataclass
class Workflow:
    model: type[models.Model]
    module: str
    transitions: dict[str, T]
    field: str = "status"
    guards: dict[str, Callable[..., None]] = dfield(default_factory=dict)   # action → fn(obj, actor, data)
    effects: dict[str, Callable[..., None]] = dfield(default_factory=dict)  # action → fn(obj, actor, data)

    def __post_init__(self) -> None:
        declare(self.module, {t.event for t in self.transitions.values() if t.event})

    def allowed(self, obj, user) -> list[str]:
        state = getattr(obj, self.field)
        return [a for a, t in self.transitions.items() if state in t.sources
                and has_perm(user, f"{self.module}.{t.perm}", entity_id=obj.entity_id)]

    def run(self, obj, action: str, *, actor, data: dict | None = None):
        """Apply `action` to `obj` under a row lock, inside one transaction (docs/05-etats.md)."""
        data = data or {}
        t = self.transitions.get(action)
        if t is None:
            raise InvalidTransition(getattr(obj, self.field), action)
        with transaction.atomic():
            obj = type(obj).objects.select_for_update().get(pk=obj.pk)
            ensure_perm(actor, f"{self.module}.{t.perm}", entity_id=obj.entity_id)
            before = getattr(obj, self.field)
            if before not in t.sources:
                raise InvalidTransition(before, action)
            if t.reason:
                reason = (data.get("reason") or "").strip()
                if not reason:
                    raise ValidationError({"reason": [_("A reason is required.")]})
                setattr(obj, t.reason_field, reason)
            if guard := self.guards.get(action):
                guard(obj, actor, data)
            setattr(obj, self.field, t.target)
            if t.stamp:
                setattr(obj, t.stamp, timezone.now() if isinstance(
                    obj._meta.get_field(t.stamp), models.DateTimeField) else timezone.localdate())
            if hasattr(obj, "updated_by_id"):
                obj.updated_by = actor
            if effect := self.effects.get(action):
                effect(obj, actor, data)
            obj.save()
            audit.log(actor=actor, action=f"{action}", obj=obj, data={"from": before, "to": t.target})
            if t.event:
                emit(t.event, payload(obj, actor, previous=before))
        return obj


# ── Numbering ─────────────────────────────────────────────────────────────────────────────────


def assign_number(obj, *, module: str, setting: str, name: str, on: dt.date | None = None,
                  number_field: str = "number", reset: str = "yearly", type_code: str = "") -> None:
    """Gapless number from the entity's pattern (row lock, same transaction as the save)."""
    if getattr(obj, number_field):
        return
    pattern = get_setting(module, setting, entity=obj.entity_id)
    entity = obj.entity if obj.entity_id else None
    setattr(obj, number_field, sequences.next_number(
        name=f"{module}.{name}", pattern=pattern, entity=entity or Entity.objects.get(pk=obj.entity_id),
        on=on or timezone.localdate(), reset=reset, type_code=type_code))


# ── Idempotent defaults (T11) ─────────────────────────────────────────────────────────────────


def seed(model: type[models.Model], entity: Entity | int, rows: Iterable[dict], key: str = "code") -> int:
    """Create missing rows by `key`; fill only empty fields of existing ones. Returns rows created."""
    entity_id = entity if isinstance(entity, int) else entity.pk
    created = 0
    for i, row in enumerate(rows):
        row = dict(row)
        lookup = {"entity_id": entity_id, key: row.pop(key)}
        if "order" in {f.name for f in model._meta.fields}:
            row.setdefault("order", i)
        if "is_system" in {f.name for f in model._meta.fields}:
            row.setdefault("is_system", True)
        obj = model.objects.filter(**lookup).first()
        if obj is None:
            model.objects.create(**lookup, **row)
            created += 1
            continue
        changed = [k for k, v in row.items() if getattr(obj, k) in ("", None) and v not in ("", None)]
        for k in changed:
            setattr(obj, k, row[k])
        if changed:
            obj.save(update_fields=changed)
    return created


# ── Rules helpers ─────────────────────────────────────────────────────────────────────────────


def same_entity(obj: models.Model) -> None:
    """Every foreign key to an entity-scoped object stays inside the object's entity (T10)."""
    errors: dict[str, list[str]] = {}
    for f in obj._meta.fields:
        if not f.is_relation or f.name in ("entity", "created_by", "updated_by") or not f.many_to_one:
            continue
        rel = f.related_model
        if not any(x.name == "entity" for x in rel._meta.fields):
            continue
        value = getattr(obj, f.attname)
        if value and not rel._default_manager.filter(pk=value, entity_id=obj.entity_id).exists():
            errors[f.name] = [_("This record does not belong to the same entity.")]
    if errors:
        raise ValidationError(errors)


def require(condition: bool, code: str, message: str, field_name: str = "__all__") -> None:
    if not condition:
        raise BusinessRuleError(code, message, field_name)


# ── REST resource with rights, numbering, transitions and actions ─────────────────────────────


def _body(request) -> dict:
    try:
        data = json.loads(request.body or "{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _error(exc: Exception) -> JsonResponse:
    if isinstance(exc, PermissionDenied):
        return JsonResponse({"message": _("You do not have the right to do this."),
                             "permission": exc.permission}, status=403)
    if isinstance(exc, InvalidTransition):
        return JsonResponse({"message": str(exc), "errors": {"status": [str(exc)]}}, status=409)
    if isinstance(exc, ValidationError):
        errors = exc.message_dict if hasattr(exc, "error_dict") else {"__all__": exc.messages}
        return JsonResponse({"message": _("Invalid data"), "errors": errors}, status=422)
    raise exc


REGISTRY: dict[str, list[VResource]] = {}


def show_in_menu(module: str, *slugs: str) -> None:
    """Keep these sub-records in the module menu too: work lists operated on their own (  « Work orders »)."""
    for r in REGISTRY.get(module, []):
        if r.endpoint.split("/", 1)[1] in slugs:
            r.in_menu = True


def side_menu(module: str, *pinned: str, create: str = "", counts: dict[str, str] | None = None) -> None:
    """Side menu of the module (docs/menu-lateral.md): up to 5 pinned lists, in order (4 with `create`), and the one
    resource whose « New … » button is highlighted. Sections come from `group`, set-up lists go to « Configuration »."""
    if len(pinned) + bool(create) > 5:
        raise ValueError(f"{module}: at most 5 pinned entries in the side menu, creation included")
    by_slug = {r.endpoint.split("/", 1)[1]: r for r in REGISTRY.get(module, [])}
    for slug in (*pinned, *([create] if create else [])):
        if slug not in by_slug:
            raise ValueError(f"{module}: unknown resource {slug!r} in side_menu")
    for slug in counts or {}:
        if slug not in pinned:
            raise ValueError(f"{module}: counter on {slug!r}, which is not pinned")
    for rank, slug in enumerate(pinned, 1):
        by_slug[slug].pin = rank
    if create:
        by_slug[create].create = True
    for slug, query in (counts or {}).items():   # counters on work queues only: {"leads": "status=new"}
        by_slug[slug].count = query


# An internal note was written in the chatter of a record (module 140 answers the notes that tag the AI).
note_posted = Signal()

# Switch of an add-on per record of its parent module (e.g. per association): {parent module: gate}.
# A gate has `filter(qs, module, path)` (hide the records) and `check(parent_id, module)` (refuse the writes).
PARENT_GATES: dict[str, Any] = {}


@dataclass
class VResource(Resource):
    """Resource of a vertical module: rights `<module>.<verb>_<model>`, numbering, transitions."""
    module: str = ""
    workflow: Workflow | None = None
    numbering: dict[str, Any] | None = None     # {"setting": ..., "name": ..., "date_field": ...}
    actions: dict[str, Callable[..., Any]] = dfield(default_factory=dict)  # name → fn(obj, actor, data)
    validate: Callable[[Any], None] | None = None  # extra business validation before save
    label: str = ""
    action_perms: tuple[str, ...] = ()           # permissions checked by `actions` (declared in the manifest)
    group: str = ""                              # optional heading of the generic screens (sub-domain)
    icon: str = ""                               # optional Lucide icon (kebab-case); else guessed by the screens
    short: str = ""                              # optional short label for the top menu (≈ 14 characters)
    calendar: str = ""                           # date field of the calendar view (else guessed by the screens)
    action_states: dict | None = None            # custom action → states it is possible from (  button `states`)
    in_menu: bool = False                        # a sub-record still listed in the module menu (e.g. to follow expiries)
    pin: int = 0                                 # side menu (docs/menu-lateral.md): rank among the 5 pinned entries, 0 = not
    create: bool = False                         # side menu: carries the one highlighted « New … » button of the module
    count: str = ""                              # side menu: query string of the work queue counted (e.g. "status=submitted")
    association_filter: str = ""                 # ORM filter path for the association-context selector

    def __post_init__(self) -> None:
        REGISTRY.setdefault(self.module, []).append(self)
        if "status" in self.writable:
            raise ValueError("status changes go through the workflow")
        if not self.association_filter:
            if self.model._meta.label_lower == "omni_associations.association":
                self.association_filter = "id"
            else:
                association_fk = next(
                    (
                        f
                        for f in self.model._meta.concrete_fields
                        if f.is_relation
                        and f.many_to_one
                        and f.related_model._meta.label_lower == "omni_associations.association"
                    ),
                    None,
                )
                if association_fk:
                    self.association_filter = association_fk.attname
        if "__" in self.association_filter:
            self.filters = set(self.filters) | {self.association_filter.split("__", 1)[0]}
        for extra in ("allowed_actions",):
            self.extra.setdefault(extra, lambda o: [])
        # The generic screens filter children by their link (?lease_id=…) and search by label (?name__icontains=…)
        links = {f.attname for f in self.model._meta.concrete_fields if f.many_to_one and f.attname in self.fields}
        labels = {n for n in LABEL_FIELDS if n in self.fields}
        # Calendar view: ?<date field>__gte=…&__lte=… on the dates shown on the screens.
        dates = {f.name for f in self.model._meta.concrete_fields
                 if f.get_internal_type() in ("DateField", "DateTimeField") and f.name in self.fields}
        self.filters = set(self.filters) | links | labels | dates | ({"status"} & set(self.fields)) | {"id"}

    @property
    def model_name(self) -> str:
        return self.model._meta.model_name

    def perm(self, verb: str) -> str:
        return f"{self.module}.{verb}_{self.model_name}"

    @property
    def _gate(self):
        """Per-association switch of the add-ons (PARENT_GATES), for the add-on records tied to an association."""
        return PARENT_GATES.get("associations") if self.association_filter and self.module != "associations" else None

    def association_id_of(self, obj):
        """Association a record belongs to, read along `association_filter`."""
        for name in self.association_filter.split("__"):
            obj = getattr(obj, name, None) if obj is not None else None
        return obj

    def _gated(self, qs):
        return self._gate.filter(qs, self.module, self.association_filter) if self._gate else qs

    def queryset(self, request):
        qs = self._gated(super().queryset(request))
        allowed = [e for e in accessible_entities(request.user).values_list("id", flat=True)
                   if has_perm(request.user, self.perm("view"), entity_id=e)]
        qs = qs.filter(entity_id__in=allowed)
        if hasattr(self.model, "archived_at") and request.GET.get("archived") != "true":
            qs = qs.filter(archived_at__isnull=True)
        if q := getattr(request, "_omni_q", ""):
            cond = models.Q()
            for name in self.text_fields():
                cond |= models.Q(**{f"{name}__icontains": q})
            if q.isdigit():
                cond |= models.Q(pk=int(q))
            qs = qs.filter(cond) if cond else qs.none()
        return qs

    def text_fields(self) -> list[str]:
        """Fields searched by `?q=` (every text field shown on the screens, as  's search box does)."""
        out = []
        for name in self.fields:
            try:
                f = self.model._meta.get_field(name)
            except Exception:                                     # noqa: BLE001 — computed column
                continue
            if f.get_internal_type() in TEXT_TYPES:
                out.append(name)
        return out

    def sortable(self, name: str) -> bool:
        try:
            f = self.model._meta.get_field(name.removesuffix("_id") if name.endswith("_id") else name)
        except Exception:                                         # noqa: BLE001
            return False
        return f.concrete and not f.many_to_many

    def serialize(self, obj) -> dict:
        data = super().serialize(obj)
        data["_label"] = row_label(obj)
        if self._gate:                                            # screens under /association/<slug>/<add-on>
            data["_association_id"] = self.association_id_of(obj)
        for f in self.model._meta.concrete_fields:                # linked records shown by name, not by id
            if f.many_to_one and f.attname in self.fields and getattr(obj, f.attname, None) is not None:
                try:
                    data[f"{f.name}_label"] = row_label(getattr(obj, f.name))
                except Exception:                                 # noqa: BLE001 — a dangling link keeps its id
                    pass
        user = getattr(self, "_user", None)
        if self.workflow and user is not None:
            data["allowed_actions"] = self.workflow.allowed(obj, user)
        return data

    def _set_user(self, request):
        from .api import _auth
        denied = _auth(request)
        self._user = request.user
        return denied

    def list_view(self, request):
        if denied := self._set_user(request):
            return denied
        if request.method == "GET":
            request.GET = request.GET.copy()
            request.GET.pop("archived", None)
            request._omni_q = (request.GET.pop("q", [""]) or [""])[-1].strip()
            order = request.GET.get("ordering", "")
            if order and not all(self.sortable(o.lstrip("-")) for o in order.split(",")):
                return JsonResponse({"message": f"Unknown ordering: {order}"}, status=400)
        return super().list_view(request)

    def history_view(self, request, pk: int):
        """Chatter of a record: who changed what and when (audit log), and internal notes (POST {"text"})."""
        from omni.core.models import AuditLog
        if denied := self._set_user(request):
            return denied
        try:
            obj = self.queryset(request).get(pk=pk)
        except ObjectDoesNotExist:
            return JsonResponse({"message": "Not found"}, status=404)
        if request.method == "POST":
            text = str(_body(request).get("text", "")).strip()
            if not text:
                return JsonResponse({"message": _("Write a note first."), "errors": {"text": [_("Required.")]}},
                                    status=400)
            audit.log(actor=request.user, action="note", obj=obj, data={"text": text[:4000]})
            note_posted.send(sender=type(self), resource=self, obj=obj, actor=request.user, text=text[:4000])
        elif request.method != "GET":
            return JsonResponse({"message": "Method not allowed"}, status=405)
        meta = obj._meta
        logs = (AuditLog.objects.filter(object_type=f"{meta.app_label.removeprefix('omni_')}.{meta.model_name}",
                                        object_id=str(obj.pk)).select_related("actor").order_by("-at", "-id")[:200])
        data = [{"id": a.id, "at": a.at.isoformat(), "action": a.action, "data": a.data,
                 "actor": (a.actor.get_full_name() or a.actor.get_username()) if a.actor else None} for a in logs]
        return JsonResponse({"data": data, "total": len(data)}, json_dumps_params={"default": str})

    def detail_view(self, request, pk: int):
        if denied := self._set_user(request):
            return denied
        if request.method == "DELETE":
            return JsonResponse({"message": _("Archive this record instead of deleting it.")}, status=409)
        return super().detail_view(request, pk)

    def _write(self, request, obj, created: bool):
        if denied := self._set_user(request):
            return denied
        eid = obj.entity_id or _body(request).get("entity_id") or request.headers.get("X-Omni-Entity")
        if eid and not has_perm(request.user, self.perm("add" if created else "change"), entity_id=int(eid)):
            return _error(PermissionDenied(self.perm("add" if created else "change")))
        if not created and getattr(obj, "is_final", False):
            return JsonResponse({"message": _("This record is closed and can no longer be changed.")}, status=409)
        user = request.user
        user_before = self.before_save

        def before(o, is_new: bool) -> None:
            same_entity(o)
            if self._gate:
                self._gate.check(self.association_id_of(o), self.module)
            if self.validate:
                self.validate(o)
            if is_new and hasattr(o, "created_by_id"):
                o.created_by = user
            if hasattr(o, "updated_by_id"):
                o.updated_by = user
            if is_new and self.numbering:
                date_field = self.numbering.get("date_field")
                assign_number(o, module=self.module, setting=self.numbering["setting"],
                              name=self.numbering["name"], on=getattr(o, date_field) if date_field else None,
                              number_field=self.numbering.get("field", "number"))
            if user_before:
                user_before(o, is_new)

        self.before_save = before
        shown = [n for n in self.fields if n in self.writable]
        old = {} if created else {n: _json_value(getattr(obj, n, None)) for n in shown}
        try:
            response = super()._write(request, obj, created)
        finally:
            self.before_save = user_before
        if response.status_code < 300 and obj.pk:
            new = {n: _json_value(getattr(obj, n, None)) for n in shown}
            changes = {n: [old.get(n), v] for n, v in new.items() if created and v not in (None, "") or
                       not created and old.get(n) != v}
            if created or changes:
                audit.log(actor=user, action="create" if created else "update", obj=obj,
                          data=json.loads(json.dumps({"changes": changes}, default=str)) if changes else {})
        return response

    def action_view(self, request, pk: int, action: str):
        from .api import _auth
        if denied := _auth(request):
            return denied
        if request.method != "POST":
            return JsonResponse({"message": "Method not allowed"}, status=405)
        self._user = request.user
        try:
            obj = self._gated(super().queryset(request)).get(pk=pk)
        except ObjectDoesNotExist:
            return JsonResponse({"message": "Not found"}, status=404)
        data = _body(request)
        action = action.replace("-", "_")
        try:
            if action == "archive":
                result = archive(obj, actor=request.user, perm=self.perm("change"))
            elif action == "restore":
                result = restore(obj, actor=request.user, perm=self.perm("change"))
            elif action in self.actions:
                states = (self.action_states or {}).get(action)
                state_field = self.workflow.field if self.workflow else "status"
                if states and getattr(obj, state_field, None) not in states:
                    raise InvalidTransition(getattr(obj, state_field, None), action)
                with transaction.atomic():
                    result = self.actions[action](obj, request.user, data)
            elif self.workflow and action in self.workflow.transitions:
                result = self.workflow.run(obj, action, actor=request.user, data=data)
            else:
                return JsonResponse({"message": f"Unknown action: {action}"}, status=404)
        except (PermissionDenied, InvalidTransition, ValidationError) as e:
            return _error(e)
        if isinstance(result, models.Model):
            fresh = type(result).objects.get(pk=result.pk)
            res = next((r for r in REGISTRY.get(self.module, []) if r.model is type(fresh)), None)
            if res is None:
                return JsonResponse({f.attname: _json_value(getattr(fresh, f.attname))
                                     for f in fresh._meta.concrete_fields}, json_dumps_params={"default": str})
            res._user = request.user
            return JsonResponse(res.serialize(fresh), json_dumps_params={"default": str})
        return JsonResponse({"result": result if isinstance(result, (dict, list)) else _json_value(result)},
                            json_dumps_params={"default": str})

    def urls(self):
        extra = []
        if REGISTRY.get(self.module, [None])[0] is self:      # one schema route per module
            extra.append(path(f"{self.module}/_schema",
                              csrf_exempt(lambda r, m=self.module: screens_schema_view(r, m))))
            extra.append(path(f"{self.module}/_dashboard",
                              csrf_exempt(lambda r, m=self.module: screens_dashboard_view(r, m))))
        from omni import collab
        collab.ENDPOINTS[self.model._meta.label_lower] = self.endpoint
        extra += collab.urls(self.endpoint, self.queryset, self._set_user)  # before `<pk>/<action>`
        return extra + super().urls() + [path(f"{self.endpoint}/<int:pk>/history", csrf_exempt(self.history_view)),
                                          path(f"{self.endpoint}/<int:pk>/<slug:action>",
                                              csrf_exempt(self.action_view))]

    def describe(self) -> dict:
        """Schema used by the generic web screens (list, form, actions)."""
        fields = []
        for name in self.fields:
            fname = name.removesuffix("_id")
            try:
                f = self.model._meta.get_field(fname)
            except Exception:
                fields.append({"name": name, "type": "computed", "label": name, "writable": False})
                continue
            item = {"name": name, "label": str(getattr(f, "verbose_name", name)), "writable": name in self.writable,
                    "type": f.get_internal_type(), "required": not (f.blank or f.null or f.has_default())}
            if getattr(f, "choices", None):
                item["choices"] = [{"value": v, "label": str(lbl)} for v, lbl in f.choices]
            if f.is_relation and f.related_model:
                item["related"] = f.related_model._meta.label_lower
            fields.append(item)
        return {"endpoint": self.endpoint, "model": self.model_name, "label": self.label or str(
            self.model._meta.verbose_name_plural), "fields": fields,
            "actions": list(self.workflow.transitions) if self.workflow else [],
            "custom_actions": list(self.actions), "filters": sorted(self.filters)}


def archive(obj, *, actor, perm: str):
    ensure_perm(actor, perm, entity_id=obj.entity_id)
    if getattr(obj, "FINAL", ()) and not obj.is_final:
        raise BusinessRuleError("T6", _("Close this record before archiving it."))
    obj.archived_at = timezone.now()
    obj.save(update_fields=["archived_at"])
    audit.log(actor=actor, action="archive", obj=obj)
    return obj


def restore(obj, *, actor, perm: str):
    ensure_perm(actor, perm, entity_id=obj.entity_id)
    obj.archived_at = None
    obj.save(update_fields=["archived_at"])
    audit.log(actor=actor, action="restore", obj=obj)
    return obj


def schema_view(request, module: str):
    from .api import _auth
    if denied := _auth(request):
        return denied
    resources = REGISTRY.get(module)
    if resources is None:
        return JsonResponse({"message": "Unknown module"}, status=404)
    eids = list(accessible_entities(request.user).values_list("id", flat=True))
    out = []
    for r in resources:
        if any(has_perm(request.user, r.perm("view"), entity_id=e) for e in eids):
            out.append(r.describe())
    return JsonResponse({"module": module, "resources": out})


def modules_view(request):
    from .api import _auth
    if denied := _auth(request):
        return denied
    return JsonResponse({"modules": sorted(REGISTRY)})


# ── Schema for the generic web screens (frontend/src/app/apps, same format as omni.sector) ─────

LABEL_FIELDS = ("number", "inventory_number", "name", "full_name", "title", "plate", "code", "sku", "tag",
                "barcode", "card_number", "registration", "label", "description")
EXTERNAL_LINKS = {
    "auth.user": ("associations_portal/users", "name"),
    "omni_contacts.contact": ("contacts", "name"),
    "omni_products.product": ("products/items", "name"),
}
# Links from an add-on to the records of its parent module (same picker as inside the module).
PARENT_LINKS = {
    "omni_associations.association": ("associations/associations", "name"),
    "omni_associations.section": ("associations/sections", "name"),
    "omni_associations.member": ("associations/members", "contact_label"),
    "omni_associations.election": ("associations/elections", "title"),
    "omni_associations.meeting": ("associations/meetings", "title"),
    "omni_associations.activity": ("associations/activities", "title"),
}
TEXT_TYPES = {"CharField", "SlugField", "TextField", "EmailField"}
_SCREEN_TYPES = {
    "CharField": "text", "SlugField": "text", "TextField": "textarea", "EmailField": "email", "URLField": "url",
    "IntegerField": "integer", "PositiveIntegerField": "integer", "PositiveSmallIntegerField": "integer",
    "BigIntegerField": "integer", "DecimalField": "decimal", "FloatField": "decimal", "BooleanField": "boolean",
    "DateField": "date", "DateTimeField": "datetime", "TimeField": "time", "JSONField": "json",
    "UUIDField": "text", "BigAutoField": "integer", "AutoField": "integer",
}


def row_label(obj) -> str:
    """Display label of a record: its number, name, title… or « #id »."""
    for name in LABEL_FIELDS:
        value = getattr(obj, name, None)
        if value not in (None, "") and not callable(value):
            display = getattr(obj, f"get_{name}_display", None)   # a coded value shows its label
            if callable(display):
                from omni.vertical_i18n import label_fr
                return label_fr(str(display()))[:120]
            from omni.vertical_i18n import FR_VERTICAL
            return FR_VERTICAL.get(str(value), str(value))[:120]   # coded values (event codes…) read in French
    return f"#{obj.pk}"


def _data_name(fn) -> str:
    """Name of the third parameter of an action `fn(obj, actor, data)` (lambdas often call it `d`)."""
    import inspect
    try:
        names = list(inspect.signature(fn).parameters)
    except (TypeError, ValueError):
        return "data"
    return names[2] if len(names) > 2 else ""


def _own_source(fn) -> str:
    """Source of `fn` alone: for a lambda, the text from its `lambda` keyword (getsource gives the whole line)."""
    import inspect
    import re
    src = inspect.getsource(fn)
    if fn.__name__ == "<lambda>":
        args = r",\s*".join(inspect.signature(fn).parameters)
        m = re.search(rf"lambda\s+{args}\s*:", src)
        if m:
            src = src[m.start():]
    return src


def _passes_data_whole(src: str, name: str = "data") -> bool:
    """True when the function uses `name` otherwise than name["k"] or name.get("k") (e.g. hands it on)."""
    import re
    if not name:
        return False
    body = src.split(":", 1)[1] if src.lstrip().startswith("lambda") else src
    if not src.lstrip().startswith("lambda"):
        import ast
        import textwrap
        try:
            tree = ast.parse(textwrap.dedent(src))
        except SyntaxError:
            return True
        keyed = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
                keyed.add(id(node.value))
            if isinstance(node, ast.Attribute) and node.attr == "get" and isinstance(node.value, ast.Name):
                keyed.add(id(node.value))
        fdef = next((n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.Lambda))), tree)
        return any(isinstance(n, ast.Name) and n.id == name and id(n) not in keyed for n in ast.walk(fdef))
    return bool(re.search(rf"\b{name}\b(?!\s*\[|\.get)", body))


def _action_params_of(fn) -> tuple[list[dict], bool]:
    """Parameters read by an action `fn(obj, actor, data)`: the keys it takes from `data`."""
    import re
    try:
        src = _own_source(fn)
    except (OSError, TypeError):
        return [], True
    var = _data_name(fn)
    if not var:
        return [], False
    required = re.findall(rf'\b{var}\["(\w+)"\]', src)
    optional = re.findall(rf'\b{var}\.get\("(\w+)"', src)
    params, seen = [], set()
    for name in required + optional:
        if name in seen:
            continue
        seen.add(name)
        kind = ("date" if name in ("date", "on") or name.endswith("_on") else
                "integer" if name.endswith("_id") or name in ("count", "n") else
                "boolean" if name in ("final", "waiver_ok", "misfires_cleared", "dry_run") else
                "json" if name in ("young", "consumed", "object_ids") else
                "decimal" if any(k in name for k in ("amount", "quantity", "price", "weight", "_kg", "_g", "rate"))
                else "text")
        params.append({"name": name, "type": kind, "required": name in required and name not in optional,
                       "default": None})
    # Free JSON input only when the action hands its data on as a whole (its keys cannot be read here)
    return params, _passes_data_whole(src, var) and not params


def screens_describe(module: str) -> dict:
    from omni.vertical_i18n import label_fr as fr

    resources = REGISTRY.get(module, [])
    by_model = {r.model: r for r in resources}
    out = []
    for r in resources:
        fields = []
        for name in r.fields:
            if name == "entity_id":
                continue
            try:
                f = r.model._meta.get_field(name.removesuffix("_id") if name.endswith("_id") else name)
            except Exception:
                continue
            if f.many_to_many or f.one_to_many:
                continue
            kind = "relation" if f.many_to_one else _SCREEN_TYPES.get(f.get_internal_type(), "text")
            item = {"name": name, "field": f.name, "label": fr(str(f.verbose_name)), "type": kind,
                    "required": name in r.writable and not (f.blank or f.null or f.has_default()),
                    "writable": name in r.writable, "help": fr(str(f.help_text)) if f.help_text else "",
                    "searchable": f.get_internal_type() in TEXT_TYPES, "sortable": r.sortable(name)}
            if f.choices:
                item["type"] = "choice"
                item["choices"] = [{"value": v, "label": fr(str(lbl))} for v, lbl in f.choices]
            if f.many_to_one:
                rel = f.related_model
                if rel._meta.label_lower in EXTERNAL_LINKS:
                    ep, lf = EXTERNAL_LINKS[rel._meta.label_lower]
                    item["related"] = {"endpoint": ep, "label_field": lf}
                elif rel in by_model:
                    item["related"] = {"endpoint": by_model[rel].endpoint, "label_field": "_label", "module": module}
                elif rel._meta.label_lower in PARENT_LINKS:
                    ep, lf = PARENT_LINKS[rel._meta.label_lower]
                    item["related"] = {"endpoint": ep, "label_field": lf, "module": ep.split("/")[0]}
                else:
                    item["related"] = None
            if f.has_default() and not callable(f.default):
                item["default"] = _json_value(f.default)
            fields.append(item)
        # A sub-record (  one2many line): its link to another record of the module is required and cascades;
        # the screen shows it inside its parent, not in the module menu.
        part_of = None if r.in_menu else next((by_model[f.related_model].endpoint for f in r.model._meta.concrete_fields
                        if f.is_relation and f.many_to_one and not f.null and f.related_model in by_model
                        and f.related_model is not r.model
                        and getattr(f.remote_field, "on_delete", None) is models.CASCADE), None)
        children = []
        for rel in r.model._meta.related_objects:
            child = by_model.get(rel.related_model)
            if rel.one_to_many and child and f"{rel.field.attname}" in child.fields:
                children.append({"endpoint": child.endpoint, "fk": rel.field.attname, "label": child.label})
        actions = []
        if r.workflow:
            for name, t in r.workflow.transitions.items():
                params = [{"name": "reason", "type": "textarea", "required": True, "default": None}] if t.reason else []
                free = False                              # free JSON only if a guard or effect reads unknown keys
                for fn in (r.workflow.guards.get(name), r.workflow.effects.get(name)):
                    if fn:
                        found, whole = _action_params_of(fn)
                        free = free or whole
                        params += [p for p in found if p["name"] not in {x["name"] for x in params}]
                actions.append({"name": name.replace("_", "-"), "params": params, "free": free,
                                "sources": list(t.sources), "target": t.target})
        for name, fn in r.actions.items():
            params, free = _action_params_of(fn)
            item = {"name": name.replace("_", "-"), "params": params, "free": free}
            if states := (r.action_states or {}).get(name):
                item["sources"] = list(states)
            actions.append(item)
        actions += [{"name": "archive", "params": [], "free": False}]
        slug = r.endpoint.split("/", 1)[1]
        out.append(
            {
                "model": r.model.__name__,
                "endpoint": r.endpoint,
                "slug": slug,
                "label": r.label or slug,
                "label_plural": r.label or slug,
                "group": r.group or (_("Configuration") if issubclass(r.model, VReference) else None),
                "icon": r.icon,
                "short": r.short,
                "pin": r.pin or None,
                "create": r.create or None,
                "count": r.count or None,
                "fields": fields,
                "children": children,
                "part_of": part_of,
                "calendar": r.calendar or None,
                "actions": actions,
                "has_state": "status" in r.fields,
                "deletable": False,
                "association_filter": r.association_filter or None,
            }
        )
    return {"module": module, "number": None, "label": module, "resources": out}


def screens_schema_view(request, module: str):
    from .api import _auth
    if denied := _auth(request):
        return denied
    eids = list(accessible_entities(request.user).values_list("id", flat=True))
    resources = REGISTRY.get(module, [])

    def can(verbs):
        return any(has_perm(request.user, r.perm(v), entity_id=e) for r in resources for v in verbs for e in eids)
    rights = {"view": can(["view"]), "manage": can(["add", "change"])}
    extra = {p for r in resources for p in r.action_perms} | {
        t.perm for r in resources if r.workflow for t in r.workflow.transitions.values() if t.perm}
    rights["operate"] = rights["manage"] or any(
        has_perm(request.user, f"{module}.{p}", entity_id=e) for p in extra for e in eids)
    if not any(rights.values()):
        return JsonResponse({"message": "You do not have the right to do this.", "permission": f"{module}.view"},
                            status=403)
    data = screens_describe(module)
    cfg = next((c for c in apps.get_app_configs() if c.label == f"omni_{module}"), None)
    manifest = getattr(cfg, "manifest", None)
    data["number"] = getattr(manifest, "number", None)
    data["label"] = getattr(manifest, "label", module)
    data["rights"] = rights
    return JsonResponse(data, json_dumps_params={"default": str})


# ── Dashboards (R codes): business indicators declared per module + automatic state breakdown ──

@dataclass
class Kpi:
    """One dashboard indicator. `fn(entity_id)` returns a number; kind drives the display."""
    key: str
    label: str
    fn: Callable[[int], Any]
    kind: str = "number"          # number | money | percent
    hint: str = ""                # how it is computed, shown under the value
    tone: str = ""                # "" | "warn" (to watch) | "good"
    link: str = ""                # list it opens, "<resource slug>?<filters>" (e.g. "loans?status=overdue")


DASHBOARDS: dict[str, list[Kpi]] = {}
KPI_KINDS = {"number", "money", "percent"}


def link_kpis(module: str, links: dict[str, str]) -> None:
    """Make indicators open a list: {kpi key: "<resource slug>?<filters>"} ( : a figure leads to its records)."""
    for k in DASHBOARDS.get(module, []):
        if k.key in links:
            k.link = links[k.key]


def dashboard(module: str, *kpis: Kpi) -> None:
    """Declares the business indicators of a module (called from its dashboard.py)."""
    DASHBOARDS[module] = list(kpis)


def live(model: type[models.Model], entity_id: int, **filters) -> models.QuerySet:
    """Rows of one entity that are not archived: the base of every indicator."""
    qs = model.objects.filter(entity_id=entity_id, **filters)
    return qs.filter(archived_at__isnull=True) if hasattr(model, "archived_at") else qs


def total(qs: models.QuerySet, field: str) -> Decimal:
    return qs.aggregate(s=models.Sum(field))["s"] or Decimal("0")


def ratio(part, whole) -> Decimal:
    """Percentage rounded to one decimal; 0 when the whole is 0."""
    whole = Decimal(whole or 0)
    return (Decimal(part or 0) * 100 / whole).quantize(Decimal("0.1")) if whole else Decimal("0")


def screens_dashboard(module: str, entity_id: int) -> dict:
    from omni.vertical_i18n import label_fr as fr

    kpis = []
    for k in DASHBOARDS.get(module, []):
        value = k.fn(entity_id)
        kpis.append({"key": k.key, "label": k.label, "kind": k.kind, "hint": k.hint, "tone": k.tone,
                     "value": str(value if value is not None else 0), "link": k.link})
    states = []
    for r in REGISTRY.get(module, []):
        if "status" not in r.fields:
            continue
        f = r.model._meta.get_field("status")
        counts = dict(live(r.model, entity_id).values_list("status").annotate(n=models.Count("pk")))
        if not counts:
            continue
        states.append({"endpoint": r.endpoint, "slug": r.endpoint.split("/", 1)[1], "label": r.label,
                       "counts": [{"value": v, "label": fr(str(lbl)), "count": counts.get(v, 0)}
                                  for v, lbl in f.choices if counts.get(v)]})
    return {"module": module, "entity": entity_id, "kpis": kpis, "states": states}


def screens_dashboard_view(request, module: str):
    from .api import _auth
    if denied := _auth(request):
        return denied
    try:
        entity_id = int(request.GET.get("entity", ""))
    except ValueError:
        return JsonResponse({"message": "entity is required."}, status=400)
    resources = REGISTRY.get(module, [])
    allowed = accessible_entities(request.user).filter(pk=entity_id).exists() and any(
        has_perm(request.user, r.perm("view"), entity_id=entity_id) for r in resources)
    if not allowed:
        return JsonResponse({"message": "You do not have the right to do this.", "permission": f"{module}.view"},
                            status=403)
    return JsonResponse(screens_dashboard(module, entity_id), json_dumps_params={"default": str})


def declare_workflow_events(module: str, *workflows: Workflow) -> None:
    bus.declare(module, sorted({t.event for w in workflows for t in w.transitions.values() if t.event}))


# ── Links to the prerequisite modules (their public interfaces only) ──────────────────────────


def bill(*, entity_id: int, customer, lines: list[dict], origin: str, actor, post: bool = True):
    """Invoice a customer through module 17 (sales.services.create_invoice).
    lines: [{"label", "quantity", "unit_price", "tax_rate", "product"?}]"""
    from modules.sales import services as sales
    return sales.create_invoice(entity=Entity.objects.get(pk=entity_id), customer=customer, lines=lines,
                                origin=origin, actor=actor, post=post)


def collect(invoice, *, amount, actor, method: str = "cash", reference: str = ""):
    """Register a payment on a module-17 invoice (sales.services.register_payment)."""
    from modules.sales import services as sales
    return sales.register_payment(invoice, amount=amount, method=method, reference=reference, actor=actor)


def stock_move(*, entity_id: int, product, quantity, kind: str, reference: str, actor, **kw):
    """Move stock through module 19 (stock.services.move); kind: receipt, issue, consumption, loss…"""
    from modules.stock import services as stock
    return stock.move(entity=Entity.objects.get(pk=entity_id), product=product, quantity=quantity, kind=kind,
                      reference=reference, actor=actor, **kw)


def purchase(*, entity_id: int, supplier, lines: list[dict], origin: str, actor, confirm: bool = True):
    """Order from a supplier through module 18 (purchases.services.create_order)."""
    from modules.purchases import services as purchases
    return purchases.create_order(entity=Entity.objects.get(pk=entity_id), supplier=supplier, lines=lines,
                                  origin=origin, actor=actor, confirm=confirm)


def add_months(d: dt.date, months: int) -> dt.date:
    """Same day `months` later (clamped to the month's last day)."""
    import calendar
    y, m = divmod(d.month - 1 + months, 12)
    year, month = d.year + y, m + 1
    return d.replace(year=year, month=month, day=min(d.day, calendar.monthrange(year, month)[1]))
