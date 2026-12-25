"""Services of module 81 (docs/02-fonctionnalites.md).

RG01 Studio only modifies the modules it created; native objects are only read (links, extensions)
· RG02 codes of Studio modules start with x_ and never change · RG03 a field used by records cannot
change to an incompatible type; deleting = archiving · RG04 formulas and conditions use the bounded
language (expressions.py) and only the object's own fields · RG05 rules act on Studio records only,
at most 3 levels deep · RG06 records go through the core permission engine (studio.<module>.<object>.*)
· RG07 a package is verified (SHA-256 + Ed25519 signature) before installation · RG08 public
publication needs a moderator (installation administrator) · RG09 installed modules are read only:
duplicate to change them.
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import json
import re
from decimal import Decimal, InvalidOperation
from functools import partial
from typing import Any

from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F, Q, QuerySet
from django.utils import timezone
from django.utils.text import slugify
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.models import Grant, Position
from omni.core.permissions import PermissionDenied, ensure_perm, filter_queryset, has_perm
from omni.core.secrets import decrypt_json, encrypt_json
from omni.events import bus

from .expressions import ExpressionError, evaluate, names
from .models import (
    FieldDefinition,
    ObjectDefinition,
    PublisherKey,
    RuleDefinition,
    RuleRun,
    StudioModule,
    StudioPackage,
    StudioRecord,
)

DESIGN, PUBLISH, INSTALL = "studio.design", "studio.publish", "studio.install"
ACTIONS = ("view", "add", "change", "delete", "view_personal")
FT = FieldDefinition.Type
LICENSES = {"LGPL-3.0-or-later", "MIT", "Apache-2.0", "CC-BY-4.0", "GPL-3.0-or-later", "LicenseRef-Proprietary"}
SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
CODE = re.compile(r"^[a-z][a-z0-9_]{1,48}$")
FORMAT = "omni-studio-package/1"


# ---- design (SD01–SD03, SD07) -------------------------------------------------------------------

def _code(raw: str, field: str = "code") -> str:
    code = slugify(raw).replace("-", "_")
    if not CODE.match(code):
        raise ValidationError({field: [_("Lowercase letters, digits and _ (2 to 49), starting with a letter.")]})
    return code


def _editable(actor, module: StudioModule) -> None:
    ensure_perm(actor, DESIGN, entity_id=module.entity_id)
    if module.origin != StudioModule.Origin.LOCAL:
        raise ValidationError({"module": [_("Installed module: duplicate it to change it.")]})        # RG09


@transaction.atomic
def create_module(*, actor, entity_id: int, code: str, name: str, description: str = "", icon: str = "Blocks"
                  ) -> StudioModule:
    """A01 — RG02: code x_…"""
    ensure_perm(actor, DESIGN, entity_id=entity_id)
    code = _code(code)
    code = code if code.startswith("x_") else f"x_{code}"
    if not name.strip():
        raise ValidationError({"name": [_("This field is required.")]})
    if StudioModule.objects.filter(entity_id=entity_id, code=code).exists():
        raise ValidationError({"code": [_("This code is already used.")]})
    module = StudioModule.objects.create(entity_id=entity_id, code=code, name=name.strip(), description=description,
                                         icon=icon, created_by=actor,
                                         author=actor.get_full_name() or actor.get_username())
    audit.log(actor=actor, action="studio.module_created", obj=module, data={"code": code})
    return module


def native_model(path: str):
    """A native object (`app_label.model`) that has an entity: readable, never written (RG01)."""
    try:
        model = apps.get_model(path)
    except (LookupError, ValueError):
        return None
    if model._meta.app_label == "omni_studio" or "entity" not in {f.name for f in model._meta.concrete_fields}:
        return None
    return model


@transaction.atomic
def save_object(*, actor, module: StudioModule, code: str, name: str, name_plural: str = "", extends: str = "",
                title_field: str = "", number_prefix: str = "", obj: ObjectDefinition | None = None
                ) -> ObjectDefinition:
    """A02 — object of the module; `extends` links it to a native object (read only)."""
    _editable(actor, module)
    if extends and native_model(extends) is None:
        raise ValidationError({"extends": [_("Unknown native object.")]})
    if obj is None:
        code = _code(code)
        if module.object_defs.filter(code=code).exists():
            raise ValidationError({"code": [_("This code is already used.")]})
        obj = ObjectDefinition(module=module, code=code, order=module.object_defs.count())
    obj.name, obj.name_plural, obj.extends = name.strip(), name_plural.strip(), extends
    obj.title_field, obj.number_prefix = title_field, number_prefix.strip()[:10]
    obj.save()
    _grant_designers(obj)
    audit.log(actor=actor, action="studio.object_saved", obj=module, data={"object": obj.code})
    return obj


def _grant_designers(obj: ObjectDefinition) -> None:
    """The positions that design in this entity can use the object at once (rights stay editable)."""
    positions = Position.objects.filter(grants__permission=DESIGN, grants__deny=False,
                                        unit__entity_id=obj.module.entity_id).distinct()
    for position in positions:
        for action in ACTIONS:
            Grant.objects.get_or_create(position=position, permission=obj.perm(action), scope=Grant.Scope.ENTITY,
                                        deny=False)


COMPATIBLE: dict[str, set[str]] = {
    FT.TEXT: {FT.LONG_TEXT, FT.EMAIL, FT.PHONE}, FT.LONG_TEXT: {FT.TEXT}, FT.INTEGER: {FT.DECIMAL, FT.MONEY},
    FT.DECIMAL: {FT.MONEY}, FT.MONEY: {FT.DECIMAL}, FT.CHOICE: {FT.MULTICHOICE, FT.TEXT}}


@transaction.atomic
def save_field(*, actor, obj: ObjectDefinition, code: str, label: str, type: str, required: bool = False,
               choices: list | None = None, target: str = "", formula: str = "", default: Any = None,
               searchable: bool = False, is_personal: bool = False, show_in_list: bool = True,
               field: FieldDefinition | None = None) -> FieldDefinition:
    """A03 — RG03 (types), RG04 (formulas)."""
    _editable(actor, obj.module)
    if type not in FT.values:
        raise ValidationError({"type": [_("Unknown field type.")]})
    errors: dict[str, list[str]] = {}
    if field is None:
        code = _code(code)
        if obj.fields.filter(code=code).exists():
            errors["code"] = [_("This code is already used.")]
        field = FieldDefinition(object=obj, code=code, order=obj.fields.count())
    elif field.type != type and obj.records.exists() and type not in COMPATIBLE.get(str(field.type), set()):
        errors["type"] = [_("Records exist: this type change would lose data.")]
    if not label.strip():
        errors["label"] = [_("This field is required.")]
    clean_choices = []
    if type in (FT.CHOICE, FT.MULTICHOICE):
        for c in choices or []:
            item = c if isinstance(c, dict) else {"code": slugify(str(c)).replace("-", "_"), "label": str(c)}
            if item.get("code") and item.get("label"):
                clean_choices.append({"code": str(item["code"]), "label": str(item["label"])})
        if not clean_choices:
            errors["choices"] = [_("Give at least one choice.")]
    if type == FT.RELATION and not (obj.module.object_defs.filter(code=target).exists() or native_model(target)):
        errors["target"] = [_("Choose an object of the module or a native object.")]
    if type == FT.FORMULA:
        try:
            unknown = names(formula) - set(obj.fields.exclude(pk=field.pk).values_list("code", flat=True))
        except ExpressionError as e:
            errors["formula"] = [str(e)]
        else:
            if unknown:
                errors["formula"] = [_("Unknown fields: %(f)s") % {"f": ", ".join(sorted(unknown))}]
    if errors:
        raise ValidationError(errors)
    field.label, field.type, field.required, field.choices = label.strip(), type, required, clean_choices
    field.target, field.formula, field.default = target, formula, default
    field.searchable, field.is_personal, field.show_in_list = searchable, is_personal, show_in_list
    field.is_archived = False
    field.save()
    audit.log(actor=actor, action="studio.field_saved", obj=obj.module, data={"object": obj.code, "field": field.code})
    return field


@transaction.atomic
def archive_field(*, actor, field: FieldDefinition) -> None:
    """RG03 — a field is archived (data kept), never deleted."""
    _editable(actor, field.object.module)
    field.is_archived = True
    field.save(update_fields=["is_archived"])


ACTION_TYPES = {"set_field", "notify", "create_record", "reject"}


@transaction.atomic
def save_rule(*, actor, obj: ObjectDefinition, name: str, trigger: str, condition: str, actions: list[dict],
              rule: RuleDefinition | None = None) -> RuleDefinition:
    """A04 — RG04, RG05: expressions checked, actions limited to the module's own objects."""
    _editable(actor, obj.module)
    codes = set(obj.fields.values_list("code", flat=True))
    errors: dict[str, list[str]] = {}

    def check(expr: str, field: str, allowed: set[str]) -> None:
        try:
            unknown = names(expr) - allowed
        except ExpressionError as e:
            errors.setdefault(field, []).append(str(e))
            return
        if unknown:
            errors.setdefault(field, []).append(_("Unknown fields: %(f)s") % {"f": ", ".join(sorted(unknown))})

    if trigger not in RuleDefinition.Trigger.values:
        errors["trigger"] = [_("Unknown trigger.")]
    if condition:
        check(condition, "condition", codes)
    if not actions:
        errors["actions"] = [_("Add at least one action.")]
    for a in actions:
        kind = a.get("type")
        if kind not in ACTION_TYPES:
            errors.setdefault("actions", []).append(_("Unknown action."))
        elif kind == "set_field":
            if a.get("field") not in codes:
                errors.setdefault("actions", []).append(_("Unknown field."))
            check(str(a.get("expression", "")), "actions", codes)
        elif kind == "create_record":
            target = obj.module.object_defs.filter(code=a.get("object")).first()
            if target is None:
                errors.setdefault("actions", []).append(_("Only objects of this module can be created."))  # RG05
            else:
                for f, expr in (a.get("values") or {}).items():
                    if not target.fields.filter(code=f).exists():
                        errors.setdefault("actions", []).append(_("Unknown field."))
                    check(str(expr), "actions", codes)
        elif kind in {"notify", "reject"} and not str(a.get("message", "")).strip():
            errors.setdefault("actions", []).append(_("Write the message."))
    if errors:
        raise ValidationError(errors)
    rule = rule or RuleDefinition(object=obj)
    rule.name, rule.trigger, rule.condition, rule.actions = name.strip() or _("Rule"), trigger, condition, actions
    rule.save()
    audit.log(actor=actor, action="studio.rule_saved", obj=obj.module, data={"object": obj.code, "rule": rule.name})
    return rule


# ---- records (SD05) -----------------------------------------------------------------------------

def _active_fields(obj: ObjectDefinition) -> list[FieldDefinition]:
    return [f for f in obj.fields.all() if not f.is_archived]


def _coerce(field: FieldDefinition, value: Any, entity_id: int) -> Any:  # noqa: C901
    if value in (None, "", []):
        return None
    t = field.type
    try:
        if t in (FT.TEXT, FT.LONG_TEXT, FT.PHONE):
            return str(value)[:5000 if t == FT.LONG_TEXT else 255]
        if t == FT.EMAIL:
            if not EMAIL.match(str(value)):
                raise ValueError(_("Enter a valid email."))
            return str(value)
        if t == FT.INTEGER:
            return int(str(value))
        if t in (FT.DECIMAL, FT.MONEY):
            return str(Decimal(str(value).replace(" ", "").replace(",", ".")))
        if t == FT.DATE:
            return dt.date.fromisoformat(str(value)[:10]).isoformat()
        if t == FT.BOOLEAN:
            return value in (True, "true", "on", "1", 1)
        if t == FT.CHOICE:
            if value not in {c["code"] for c in field.choices}:
                raise ValueError(_("Unknown choice."))
            return value
        if t == FT.MULTICHOICE:
            values = value if isinstance(value, list) else [value]
            if set(values) - {c["code"] for c in field.choices}:
                raise ValueError(_("Unknown choice."))
            return values
        if t == FT.RELATION:
            return _relation(field, value, entity_id)
    except (ValueError, TypeError, InvalidOperation) as e:
        raise ValidationError({field.code: [str(e) if str(e) else _("Invalid value.")]}) from None
    return value


def _relation(field: FieldDefinition, value: Any, entity_id: int) -> str:
    target = field.object.module.object_defs.filter(code=field.target).first()
    if target is not None:
        ok = StudioRecord.objects.filter(pk=value, object=target, entity_id=entity_id).exists()
    else:
        model = native_model(field.target)
        ok = bool(model and model._default_manager.filter(pk=value, entity_id=entity_id).exists())   # read only
    if not ok:
        raise ValueError(_("Linked record not found."))
    return str(value)


def _validate(obj: ObjectDefinition, entity_id: int, data: dict, current: dict | None = None) -> dict:
    out: dict = dict(current or {})
    errors: dict[str, list[str]] = {}
    for field in _active_fields(obj):
        if field.type == FT.FORMULA:
            continue
        if field.code in data:
            try:
                out[field.code] = _coerce(field, data[field.code], entity_id)
            except ValidationError as e:
                errors.update(e.message_dict)
        elif current is None and field.default is not None:
            out[field.code] = field.default
        if field.required and out.get(field.code) in (None, "", []):
            errors.setdefault(field.code, [_("This field is required.")])
    if errors:
        raise ValidationError(errors)
    return _compute(obj, out)


def _variables(obj: ObjectDefinition, data: dict) -> dict:
    env: dict = {}
    for f in obj.fields.all():
        v = data.get(f.code)
        if f.type in (FT.DECIMAL, FT.MONEY, FT.FORMULA) and isinstance(v, str):
            try:
                v = Decimal(v)
            except InvalidOperation:
                pass
        if f.type == FT.DATE and isinstance(v, str):
            v = dt.date.fromisoformat(v)
        env[f.code] = v
    return env


def _compute(obj: ObjectDefinition, data: dict) -> dict:
    for f in _active_fields(obj):
        if f.type == FT.FORMULA and f.formula:
            try:
                value = evaluate(f.formula, _variables(obj, data))
            except ExpressionError:
                value = None
            data[f.code] = (str(value) if isinstance(value, (Decimal, dt.date)) else value)
    return data


def _number(obj: ObjectDefinition, entity_id: int) -> str:
    if not obj.number_prefix:
        return ""
    last = (StudioRecord.objects.select_for_update().filter(object=obj, entity_id=entity_id)
            .exclude(number="").count())
    return f"{obj.number_prefix}{last + 1:05d}"


@transaction.atomic
def create_record(*, actor, obj: ObjectDefinition, entity_id: int, data: dict, parent_id: str = "",
                  _depth: int = 0) -> StudioRecord:
    """A05 — RG06 rights, validation, formulas, numbering, rules."""
    if actor is not None:
        ensure_perm(actor, obj.perm("add"), entity_id=entity_id)
    if obj.module.entity_id != entity_id or not obj.is_active or not obj.module.is_active:
        raise PermissionDenied(obj.perm("add"))
    if obj.extends:
        model = native_model(obj.extends)
        if not parent_id or not (model and model._default_manager.filter(pk=parent_id, entity_id=entity_id).exists()):
            raise ValidationError({"parent_id": [_("Choose the record this sheet complements.")]})
    clean = _validate(obj, entity_id, data)
    clean = _run_rules(obj, None, clean, "create", actor, entity_id, _depth)
    record = StudioRecord.objects.create(object=obj, entity_id=entity_id, data=clean, parent_id=str(parent_id or ""),
                                         number=_number(obj, entity_id), created_by=actor, updated_by=actor)
    audit.log(actor=actor, action="studio.record_created", obj=record, data={"object": obj.perm("")[:-1]})
    _emit("studio.record_created", record)
    return record


@transaction.atomic
def update_record(*, actor, record: StudioRecord, data: dict) -> StudioRecord:
    obj = record.object
    ensure_perm(actor, obj.perm("change"), entity_id=record.entity_id)
    if record.archived_at:
        raise ValidationError({"record": [_("Archived record.")]})
    before = dict(record.data)
    clean = _validate(obj, record.entity_id, data, current=record.data)
    clean = _run_rules(obj, before, clean, "update", actor, record.entity_id, 0)
    record.data, record.updated_by = clean, actor
    record.save()
    changed = sorted(k for k in set(before) | set(clean) if before.get(k) != clean.get(k))
    personal = {f.code for f in obj.fields.all() if f.is_personal}
    audit.log(actor=actor, action="studio.record_updated", obj=record,
              data={"fields": changed, "values": {k: [before.get(k), clean.get(k)] for k in changed
                                                  if k not in personal}})
    _emit("studio.record_updated", record)
    return record


@transaction.atomic
def archive_record(*, actor, record: StudioRecord) -> StudioRecord:
    ensure_perm(actor, record.object.perm("delete"), entity_id=record.entity_id)
    record.archived_at = timezone.now()
    record.save(update_fields=["archived_at"])
    audit.log(actor=actor, action="studio.record_archived", obj=record)
    return record


def _emit(event: str, record: StudioRecord) -> None:
    payload = {"record_id": record.pk, "entity_id": record.entity_id, "module": record.object.module.code,
               "object": record.object.code}
    transaction.on_commit(lambda: bus.publish(event, payload))


def _run_rules(obj: ObjectDefinition, before: dict | None, data: dict, moment: str, actor, entity_id: int,
               depth: int) -> dict:
    """RG05 — set fields, reject, notify the author, create records of the module (3 levels at most)."""
    for rule in obj.rules.filter(is_active=True):
        if rule.trigger not in (moment, RuleDefinition.Trigger.SAVE):
            continue
        env = _variables(obj, data)
        try:
            if rule.condition and not evaluate(rule.condition, env):
                continue
            for a in rule.actions:
                if a["type"] == "reject":
                    raise ValidationError({"__all__": [str(a["message"])]})
                if a["type"] == "set_field":
                    value = evaluate(a["expression"], _variables(obj, data))
                    field = obj.fields.get(code=a["field"])
                    data[a["field"]] = _coerce(field, str(value) if isinstance(value, (Decimal, dt.date)) else value,
                                               entity_id)
                    data = _compute(obj, data)
                elif a["type"] == "notify" and actor is not None:
                    _notify(actor, entity_id, str(a["message"]), obj)
                elif a["type"] == "create_record":
                    if depth >= 3:
                        raise ExpressionError("rules nested more than 3 levels")
                    target = obj.module.object_defs.get(code=a["object"])
                    values = {f: evaluate(str(e), _variables(obj, data)) for f, e in (a.get("values") or {}).items()}
                    values = {k: str(v) if isinstance(v, (Decimal, dt.date)) else v for k, v in values.items()}
                    transaction.on_commit(partial(create_record, actor=None, obj=target, entity_id=entity_id,
                                                  data=values, _depth=depth + 1))
            RuleRun.objects.create(rule=rule, ok=True)
        except ExpressionError as e:
            RuleRun.objects.create(rule=rule, ok=False, message=str(e)[:300])
    return data


def _notify(actor, entity_id: int, message: str, obj: ObjectDefinition) -> None:
    try:
        from modules.notifications.models import Notification
    except ImportError:                      # module 5 not loaded
        return
    Notification.objects.create(entity_id=entity_id, recipient=actor, kind="studio", event="studio.rule",
                                title=message[:200], link=f"/studio/apps/{obj.module.code}/{obj.code}")


def visible_records(user, obj: ObjectDefinition) -> QuerySet[StudioRecord]:
    return filter_queryset(StudioRecord.objects.filter(object=obj, archived_at__isnull=True), user, obj.perm("view"))


def serialize_record(user, record: StudioRecord, cache: dict | None = None) -> dict:
    obj = record.object
    cache = {} if cache is None else cache
    key = (obj.pk, record.entity_id)
    if key not in cache:
        cache[key] = has_perm(user, obj.perm("view_personal"), entity_id=record.entity_id)
    data = {k: v for k, v in record.data.items()
            if cache[key] or k not in {f.code for f in obj.fields.all() if f.is_personal}}
    title = record.data.get(obj.title_field) if obj.title_field else None
    return {"id": record.pk, "number": record.number, "title": title or record.number or f"#{record.pk}",
            "data": data, "parent_id": record.parent_id, "created_at": record.created_at,
            "updated_at": record.updated_at}


# ---- packages and publication (SD09) ------------------------------------------------------------

def definition(module: StudioModule) -> dict:
    return {"code": module.code, "name": module.name, "description": module.description, "icon": module.icon,
            "objects": [{
                "code": o.code, "name": o.name, "name_plural": o.name_plural, "extends": o.extends,
                "title_field": o.title_field, "number_prefix": o.number_prefix,
                "fields": [{k: getattr(f, k) for k in ("code", "label", "type", "required", "default", "choices",
                                                       "target", "formula", "searchable", "is_personal",
                                                       "show_in_list", "is_archived")} for f in o.fields.all()],
                "rules": [{"name": r.name, "trigger": r.trigger, "condition": r.condition, "actions": r.actions,
                           "is_active": r.is_active} for r in o.rules.all()]} for o in module.object_defs.all()]}


def _canonical(doc: dict) -> bytes:
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def publisher_key() -> PublisherKey:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    key = PublisherKey.objects.first()
    if key:
        return key
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    raw = private.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                                serialization.NoEncryption())
    return PublisherKey.objects.create(public_key=base64.b64encode(public).decode(),
                                       private_encrypted=encrypt_json({"key": base64.b64encode(raw).decode()}),
                                       fingerprint=hashlib.sha256(public).hexdigest())


def _sign(payload: dict) -> dict:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    key = publisher_key()
    private = Ed25519PrivateKey.from_private_bytes(base64.b64decode(decrypt_json(key.private_encrypted)["key"]))
    body = _canonical(payload)
    return {"payload": payload, "checksum": hashlib.sha256(body).hexdigest(), "public_key": key.public_key,
            "signature": base64.b64encode(private.sign(body)).decode()}


def verify(document: dict) -> tuple[dict, str, str]:
    """RG07 — returns (payload, checksum, publisher fingerprint) or raises ValidationError."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    try:
        payload = document["payload"]
        body = _canonical(payload)
        public = base64.b64decode(document["public_key"])
        if hashlib.sha256(body).hexdigest() != document["checksum"]:
            raise ValidationError({"package": [_("The package was modified (checksum).")]})
        Ed25519PublicKey.from_public_bytes(public).verify(base64.b64decode(document["signature"]), body)
    except ValidationError:
        raise
    except (KeyError, TypeError, ValueError, InvalidSignature):
        raise ValidationError({"package": [_("Invalid or unsigned package.")]}) from None
    if payload.get("format") != FORMAT:
        raise ValidationError({"package": [_("Unknown package format.")]})
    return payload, document["checksum"], hashlib.sha256(public).hexdigest()


def _semver(v: str) -> tuple[int, int, int]:
    m = SEMVER.match(v)
    if not m:
        raise ValidationError({"version": [_("Version as MAJOR.MINOR.PATCH, e.g. 1.0.0.")]})
    return int(m[1]), int(m[2]), int(m[3])


@transaction.atomic
def package(*, actor, module: StudioModule, version: str, license: str, notes: str = "") -> StudioPackage:
    """A06 — signed, versioned export of a module created here."""
    ensure_perm(actor, PUBLISH, entity_id=module.entity_id)
    if module.origin != StudioModule.Origin.LOCAL:
        raise ValidationError({"module": [_("Only a module created here can be published.")]})
    if license not in LICENSES:
        raise ValidationError({"license": [_("Choose a licence from the list.")]})
    previous = [_semver(p.version) for p in module.packages.all()]
    if previous and _semver(version) <= max(previous):
        raise ValidationError({"version": [_("The version must be higher than %(v)s.") % {
            "v": ".".join(map(str, max(previous)))}]})
    _semver(version)
    payload = {"format": FORMAT, "module": definition(module), "version": version, "license": license,
               "author": module.author, "notes": notes, "created_at": timezone.now().isoformat()}
    doc = _sign(payload)
    pkg = StudioPackage.objects.create(module=module, code=module.code, name=module.name, version=version,
                                       license=license, content=doc, checksum=doc["checksum"],
                                       fingerprint=publisher_key().fingerprint, notes=notes, created_by=actor)
    module.version, module.license = version, license
    module.save(update_fields=["version", "license"])
    audit.log(actor=actor, action="studio.packaged", obj=module, data={"version": version})
    return pkg


@transaction.atomic
def submit(*, actor, pkg: StudioPackage) -> StudioPackage:
    """A07 — proposed for public publication (RG08)."""
    ensure_perm(actor, PUBLISH, entity_id=pkg.module.entity_id if pkg.module else 0)
    if pkg.status not in (StudioPackage.Status.DRAFT, StudioPackage.Status.REJECTED):
        raise ValidationError({"package": [_("Already submitted or published.")]})
    if pkg.license == "LicenseRef-Proprietary":
        raise ValidationError({"license": [_("A proprietary module cannot be published for the community.")]})
    pkg.status = StudioPackage.Status.SUBMITTED
    pkg.save(update_fields=["status"])
    return pkg


@transaction.atomic
def moderate(*, actor, pkg: StudioPackage, approve: bool, comment: str = "") -> StudioPackage:
    """A08 — RG08: the installation administrator reviews (security, quality) before publication."""
    if not actor.is_superuser:
        raise PermissionDenied("studio.moderate")
    if pkg.status != StudioPackage.Status.SUBMITTED:
        raise ValidationError({"package": [_("Nothing to review.")]})
    if not approve and not comment.strip():
        raise ValidationError({"comment": [_("Explain the refusal.")]})
    pkg.status = StudioPackage.Status.PUBLISHED if approve else StudioPackage.Status.REJECTED
    pkg.review_comment, pkg.reviewed_by = comment, actor
    pkg.published_at = timezone.now() if approve else None
    pkg.save()
    audit.log(actor=actor, action="studio.moderated", obj=pkg, data={"approved": approve})
    if approve:
        transaction.on_commit(lambda: bus.publish("studio.package_published", {
            "code": pkg.code, "version": pkg.version, "entity_id": pkg.module.entity_id if pkg.module else None}))
    return pkg


@transaction.atomic
def install(*, actor, entity_id: int, document: dict) -> StudioModule:
    """A09 — verify (RG07), then create the module, or upgrade it (same publisher, higher version)."""
    ensure_perm(actor, INSTALL, entity_id=entity_id)
    payload, checksum, fingerprint = verify(document)
    spec = payload["module"]
    existing = StudioModule.objects.filter(entity_id=entity_id, code=spec["code"]).first()
    if existing:
        if existing.origin != StudioModule.Origin.PACKAGE or existing.package_fingerprint != fingerprint:
            raise ValidationError({"package": [_("A module with this code already exists here.")]})
        if _semver(payload["version"]) <= _semver(existing.version):
            raise ValidationError({"package": [_("This version is already installed.")]})
        module = existing
    else:
        module = StudioModule.objects.create(entity_id=entity_id, code=spec["code"], name=spec["name"],
                                             origin=StudioModule.Origin.PACKAGE, package_fingerprint=fingerprint,
                                             created_by=actor)
    module.name, module.description, module.icon = spec["name"], spec.get("description", ""), spec.get("icon", "Blocks")
    module.version, module.license, module.author = payload["version"], payload["license"], payload.get("author", "")
    module.save()
    _apply_definition(module, spec)
    StudioPackage.objects.filter(checksum=checksum).update(installs=F("installs") + 1)
    audit.log(actor=actor, action="studio.installed", obj=module, data={"version": payload["version"],
                                                                        "publisher": fingerprint[:16]})
    return module


def _apply_definition(module: StudioModule, spec: dict) -> None:
    """Upgrade keeps data: fields only added, updated or archived; incompatible type changes refused."""
    for order, o in enumerate(spec.get("objects", [])):
        obj, _created = ObjectDefinition.objects.update_or_create(module=module, code=o["code"], defaults={
            "name": o["name"], "name_plural": o.get("name_plural", ""), "extends": o.get("extends", ""),
            "title_field": o.get("title_field", ""), "number_prefix": o.get("number_prefix", ""), "order": order})
        if obj.extends and native_model(obj.extends) is None:
            raise ValidationError({"package": [_("The package needs a module that is not installed: %(m)s") % {
                "m": obj.extends}]})
        incoming = {f["code"] for f in o.get("fields", [])}
        for i, f in enumerate(o.get("fields", [])):
            current = obj.fields.filter(code=f["code"]).first()
            if current and current.type != f["type"] and obj.records.exists() and \
                    f["type"] not in COMPATIBLE.get(str(current.type), set()):
                raise ValidationError({"package": [_("Incompatible change of field %(f)s.") % {"f": f["code"]}]})
            FieldDefinition.objects.update_or_create(object=obj, code=f["code"], defaults={
                **{k: f.get(k) for k in ("label", "type", "required", "choices", "target", "formula", "searchable",
                                         "is_personal", "show_in_list", "is_archived")},
                "default": f.get("default"), "order": i, "target": f.get("target") or "",
                "formula": f.get("formula") or "", "choices": f.get("choices") or []})
        obj.fields.exclude(code__in=incoming).update(is_archived=True)
        obj.rules.all().delete()
        for r in o.get("rules", []):
            RuleDefinition.objects.create(object=obj, name=r["name"], trigger=r["trigger"],
                                          condition=r.get("condition", ""), actions=r.get("actions", []),
                                          is_active=r.get("is_active", True))
        _grant_designers(obj)


@transaction.atomic
def duplicate(*, actor, module: StudioModule, code: str, name: str) -> StudioModule:
    """A10 — editable copy (definitions only) of an installed module."""
    copy = create_module(actor=actor, entity_id=module.entity_id, code=code, name=name,
                         description=module.description, icon=module.icon)
    _apply_definition(copy, definition(module))
    return copy


# ---- integration with the core: global search and AI tools --------------------------------------

def search_provider(*, user, query: str, limit: int):
    from omni.search import Hit
    hits = []
    fields = FieldDefinition.objects.filter(searchable=True, is_archived=False, object__is_active=True,
                                            object__module__is_active=True).select_related("object__module")
    for f in fields:
        q = Q(**{f"data__{f.code}__icontains": query})
        for r in visible_records(user, f.object).filter(q)[:limit]:
            data = serialize_record(user, r)
            hits.append(Hit("studio", f.object.code, str(r.pk), str(data["title"]),
                            f"{f.object.module.name} · {f.object.name}",
                            f"/studio/apps/{f.object.module.code}/{f.object.code}?record={r.pk}"))
            if len(hits) >= limit:
                return hits
    return hits


def register_ai_tools() -> None:
    from omni.ai_tools import Tool, register

    def _object(entity_id: int, module: str, obj: str) -> ObjectDefinition:
        o = ObjectDefinition.objects.select_related("module").filter(module__entity_id=entity_id, module__code=module,
                                                                    code=obj).first()
        if o is None:
            raise ValueError("unknown Studio object")
        return o

    def list_records(*, user, entity_id: int, module: str, object: str) -> dict:
        o = _object(entity_id, module, object)
        return {"records": [serialize_record(user, r) for r in visible_records(user, o)[:20]]}

    def add_record(*, user, entity_id: int, module: str, object: str, data: dict) -> dict:
        r = create_record(actor=user, obj=_object(entity_id, module, object), entity_id=entity_id, data=data)
        return {"id": r.pk, "number": r.number}

    register(Tool(name="studio_list_records", module="studio", access="read",
                  description="List records of an object created in Omni Studio (module code, object code).",
                  parameters={"type": "object", "properties": {"module": {"type": "string"},
                                                               "object": {"type": "string"}},
                              "required": ["module", "object"]}, handler=list_records))
    register(Tool(name="studio_create_record", module="studio", access="write",
                  description="Create a record of an Omni Studio object with field values.",
                  parameters={"type": "object", "properties": {"module": {"type": "string"},
                                                               "object": {"type": "string"},
                                                               "data": {"type": "object"}},
                              "required": ["module", "object", "data"]}, handler=add_record))
