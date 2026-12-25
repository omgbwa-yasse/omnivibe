"""Module parameters (omni-module-builder §3.1, §8 "Paramètres").

Specs come from each module's manifest (`settings:`). Values live in `SettingValue`, one row per
level. `get_setting` resolves user → unit → entity → organisation → default: the closest value
wins, unless a higher level marked its value `imposed`. Never read `SettingValue` directly.
"""
from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any

from django.apps import apps
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _

from omni.registry.manifest import SETTING_LEVELS

from . import audit
from .models import Entity, SettingValue, Unit
from .permissions import PermissionDenied, has_perm


@dataclass(frozen=True)
class SettingSpec:
    module: str
    key: str
    code: str
    type: str
    default: Any
    scope: tuple[str, ...] = ("entity",)
    editable_by: str = ""
    section: str = "general"
    label: str = ""
    help: str = ""
    min: float | None = None
    max: float | None = None
    choices: tuple[str, ...] = ()
    lock_after_use: bool = False
    requires_tokens: tuple[str, ...] = ()
    depends_on: str = ""
    extra: dict = field(default_factory=dict)

    @classmethod
    def from_manifest(cls, module: str, d: dict) -> SettingSpec:
        known = {"key", "code", "type", "default", "scope", "editable_by", "section", "label", "help", "min", "max",
                 "choices", "lock_after_use", "requires_tokens", "depends_on"}
        return cls(module=module, key=d["key"], code=d["code"], type=d["type"], default=d["default"],
                   scope=tuple(d.get("scope") or ("entity",)), editable_by=d.get("editable_by", ""),
                   section=d.get("section", "general"), label=d.get("label", ""), help=d.get("help", ""),
                   min=d.get("min"), max=d.get("max"), choices=tuple(d.get("choices") or ()),
                   lock_after_use=bool(d.get("lock_after_use")), requires_tokens=tuple(d.get("requires_tokens") or ()),
                   depends_on=d.get("depends_on", ""), extra={k: v for k, v in d.items() if k not in known})


def _manifests():
    from omni.apps import OmniModuleConfig
    for app in apps.get_app_configs():
        if isinstance(app, OmniModuleConfig) and app.manifest is not None:
            yield app.manifest


def specs(module: str) -> dict[str, SettingSpec]:
    """Parameters declared by a loaded module (and by its loaded add-ons, which extend their parent)."""
    out: dict[str, SettingSpec] = {}
    for m in _manifests():
        if m.name == module or m.parent == module:
            for d in m.settings:
                out[d["key"]] = SettingSpec.from_manifest(module, d)
    return out


def spec(module: str, key: str) -> SettingSpec:
    try:
        return specs(module)[key]
    except KeyError:
        raise LookupError(f"Unknown setting {module}.{key}") from None


# ── Usage locks (P.. "verrouillé après usage") ───────────────────────────────────────────────
_USAGE: dict[tuple[str, str], Callable[[int], bool]] = {}


def register_usage(module: str, key: str, used: Callable[[int], bool]) -> None:
    """`used(entity_id)` tells whether the parameter already produced data (it is then locked)."""
    _USAGE[(module, key)] = used


def is_locked(s: SettingSpec, entity_id: int | None) -> bool:
    check = _USAGE.get((s.module, s.key))
    return bool(s.lock_after_use and check and entity_id and check(entity_id))


# ── Resolution ───────────────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Resolved:
    value: Any
    source: str          # "default" or a level
    imposed: bool


def _targets(s: SettingSpec, *, entity: Entity | int | None, unit: Unit | int | None, user) -> list[tuple[str, int]]:
    entity_id: int | None
    org_id: int | None
    if isinstance(entity, Entity):
        entity_id, org_id = entity.pk, entity.organisation_id
    elif entity:
        entity_id, org_id = int(entity), _organisation_of(int(entity))
    else:
        entity_id = org_id = None
    unit_id = unit.pk if isinstance(unit, Unit) else unit
    pairs: dict[str, int | None] = {"user": getattr(user, "pk", None), "unit": unit_id, "entity": entity_id,
                                    "organisation": org_id}
    return [(lvl, v) for lvl in SETTING_LEVELS if lvl in s.scope and (v := pairs[lvl])]


def _organisation_of(entity_id: int) -> int | None:
    """An entity's organisation never changes in practice: cached for an hour."""
    key = f"omni:entity-org:{entity_id}"
    org = cache.get(key)
    if org is None:
        org = Entity.objects.filter(pk=entity_id).values_list("organisation_id", flat=True).first()
        if org is not None:
            cache.set(key, org, 3600)
    return org


def _version(module: str, key: str) -> int:
    return cache.get_or_set(f"omni:setting:v:{module}:{key}", 1, None) or 1


def resolve(module: str, key: str, *, entity: Entity | int | None = None, unit: Unit | int | None = None,
            user=None) -> Resolved:
    s = spec(module, key)
    targets = _targets(s, entity=entity, unit=unit, user=user)
    # Cached only outside transactions: a value read inside one may still be rolled back.
    cacheable = not transaction.get_connection().in_atomic_block
    cache_key = f"omni:setting:{module}:{key}:{_version(module, key)}:" + ",".join(f"{a}{b}" for a, b in targets)
    hit = cache.get(cache_key) if cacheable else None
    if hit is not None:
        return hit
    rows = {(r.level, r.target_id): r for r in SettingValue.objects.filter(module=module, key=key).filter(
        level__in=[t[0] for t in targets], target_id__in=[t[1] for t in targets])}
    found = [rows[t] for t in targets if t in rows]          # closest first
    imposed = [r for r in reversed(found) if r.imposed]      # highest imposed wins
    if imposed:
        result = Resolved(imposed[0].value, imposed[0].level, True)
    elif found:
        result = Resolved(found[0].value, found[0].level, False)
    else:
        result = Resolved(s.default, "default", False)
    if cacheable:
        cache.set(cache_key, result, 300)
    return result


def get_setting(module: str, key: str, *, entity: Entity | int | None = None, unit: Unit | int | None = None,
                user=None) -> Any:
    """Typed value of a parameter for this context (see module docstring)."""
    return resolve(module, key, entity=entity, unit=unit, user=user).value


# ── Validation ───────────────────────────────────────────────────────────────────────────────
def clean_value(s: SettingSpec, value: Any) -> Any:
    def bad(msg: str):
        return ValidationError({s.key: [msg]})
    t = s.type
    if t == "boolean":
        if isinstance(value, str):
            value = value.strip().lower() in {"1", "true", "on", "yes", "oui"}
        return bool(value)
    if t in {"integer", "duration"}:
        try:
            value = int(value)
        except (TypeError, ValueError):
            raise bad(_("Enter a whole number.")) from None
    if t == "decimal":
        try:
            value = str(Decimal(str(value)))
        except InvalidOperation:
            raise bad(_("Enter a number.")) from None
    if t in {"integer", "duration", "decimal"}:
        n = float(value)
        if s.min is not None and n < s.min:
            raise bad(_("The minimum is %(v)s.") % {"v": s.min})
        if s.max is not None and n > s.max:
            raise bad(_("The maximum is %(v)s.") % {"v": s.max})
        return value
    if t == "choice":
        if value not in s.choices:
            raise bad(_("Choose one of the proposed values."))
        return value
    if t == "multichoice":
        value = list(value or [])
        if set(value) - set(s.choices):
            raise bad(_("Choose among the proposed values."))
        return value
    if t == "i18n_text":
        if not isinstance(value, dict) or not all(isinstance(v, str) for v in value.values()):
            raise bad(_("Enter a text per language."))
        return {k[:5]: v.strip() for k, v in value.items()}
    if t == "date":
        try:
            return dt.date.fromisoformat(str(value)).isoformat()
        except ValueError:
            raise bad(_("Enter a valid date.")) from None
    if t == "time":
        try:
            return dt.time.fromisoformat(str(value)).isoformat(timespec="minutes")
        except ValueError:
            raise bad(_("Enter a valid time.")) from None
    if t == "template":
        from .sequences import validate_pattern
        value = str(value or "").strip()
        try:
            validate_pattern(value, required=s.requires_tokens)
        except ValueError as e:
            raise bad(str(e)) from None
        return value
    if t == "json":
        return value
    value = str(value if value is not None else "").strip()        # text, reference
    if s.max is not None and len(value) > s.max:
        raise bad(_("At most %(v)s characters.") % {"v": int(s.max)})
    return value


# ── Writes ───────────────────────────────────────────────────────────────────────────────────
def _scope_entity(level: str, target_id: int, entity_id: int | None) -> int | None:
    if level == "entity":
        return target_id
    if level == "unit":
        return Unit.objects.filter(pk=target_id).values_list("entity_id", flat=True).first()
    return entity_id


def _ensure_can_edit(actor, s: SettingSpec, level: str, entity_id: int | None) -> None:
    if getattr(actor, "is_superuser", False):
        return
    if level == "organisation":       # organisation-wide values: installation administrators only
        raise PermissionDenied(s.editable_by or "omni.organisation_settings")
    if level == "user":
        return                        # a person tunes their own preferences
    if not s.editable_by or not entity_id or not has_perm(actor, s.editable_by, entity_id=entity_id):
        raise PermissionDenied(s.editable_by or "omni.settings")


def _bump(module: str, key: str) -> None:
    try:
        cache.incr(f"omni:setting:v:{module}:{key}")
    except ValueError:
        cache.set(f"omni:setting:v:{module}:{key}", 2, None)


@transaction.atomic
def set_setting(module: str, key: str, value: Any, *, actor, level: str = "entity", target_id: int,
                imposed: bool = False) -> SettingValue:
    """Write a parameter at one level: right, validation, lock after use, audit (old → new)."""
    s = spec(module, key)
    if level not in s.scope:
        raise ValidationError({key: [_("This parameter cannot be set at this level.")]})
    if level == "user" and getattr(actor, "pk", None) != target_id:
        raise PermissionDenied(s.editable_by or "omni.settings")
    entity_id = _scope_entity(level, target_id, None)
    _ensure_can_edit(actor, s, level, entity_id)
    cleaned = clean_value(s, value)
    row = SettingValue.objects.select_for_update().filter(module=module, key=key, level=level,
                                                         target_id=target_id).first()
    old = row.value if row else resolve(module, key, entity=entity_id).value
    if cleaned != old and is_locked(s, entity_id):
        raise ValidationError({key: [_("This parameter is locked: it has already been used.")]})
    row = row or SettingValue(module=module, key=key, level=level, target_id=target_id, entity_id=entity_id)
    row.value, row.imposed = cleaned, imposed
    row.updated_by = actor if getattr(actor, "is_authenticated", False) else None
    row.save()
    audit.log(actor=actor, action="setting.changed", obj=row,
              data={"module": module, "key": key, "code": s.code, "level": level, "old": old, "new": cleaned,
                    "imposed": imposed})
    transaction.on_commit(lambda: _bump(module, key))
    _bump(module, key)
    return row


@transaction.atomic
def reset_setting(module: str, key: str, *, actor, level: str = "entity", target_id: int) -> None:
    """Back to the inherited value (the row at this level is removed)."""
    s = spec(module, key)
    row = SettingValue.objects.filter(module=module, key=key, level=level, target_id=target_id).first()
    if row is None:
        return
    entity_id = _scope_entity(level, target_id, None)
    _ensure_can_edit(actor, s, level, entity_id)
    inherited = {"entity": "organisation", "unit": "entity", "user": "unit"}
    if is_locked(s, entity_id):
        raise ValidationError({key: [_("This parameter is locked: it has already been used.")]})
    audit.log(actor=actor, action="setting.reset", obj=row,
              data={"module": module, "key": key, "code": s.code, "level": level, "old": row.value,
                    "to": inherited.get(level, "default")})
    row.delete()
    _bump(module, key)
