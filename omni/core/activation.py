"""Module activation per entity (module 3, Registre).

`Entity.enabled_modules` lists the business modules and add-ons switched on for the entity;
an empty list means every loaded module (installations that never configured it keep working).
Core modules are always on. The permission engine refuses every right of a module that is
off for the entity, so services, lists, search and imports all follow without extra code.
"""
from __future__ import annotations

import time

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _

TTL = 30.0
_cache: dict[int, tuple[float, frozenset[str] | None]] = {}


def _graph():
    return settings.OMNI_GRAPH


def optional_modules() -> list[str]:
    """Loaded modules an entity may switch on or off (everything except the core)."""
    return [n for n in settings.OMNI_MODULES if not _graph().manifests[n].is_core]


def is_core(module: str) -> bool:
    m = _graph().manifests.get(module)
    return m is None or m.is_core          # unknown prefixes (e.g. "omni.settings") are never blocked


def enabled_set(entity_id: int) -> frozenset[str] | None:
    """None = everything enabled."""
    now = time.monotonic()
    hit = _cache.get(entity_id)
    if hit and now - hit[0] < TTL:
        return hit[1]
    from .models import Entity
    raw = Entity.objects.filter(pk=entity_id).values_list("enabled_modules", flat=True).first()
    value = frozenset(raw) if raw else None
    _cache[entity_id] = (now, value)
    return value


def is_enabled(module: str, entity_id: int) -> bool:
    if is_core(module):
        return True
    enabled = enabled_set(entity_id)
    return enabled is None or module in enabled


def disabled_entities(module: str) -> list[int]:
    """Entities where `module` is off (for queryset filters)."""
    if is_core(module):
        return []
    from .models import Entity
    return [pk for pk, mods in Entity.objects.exclude(enabled_modules=[]).values_list("pk", "enabled_modules")
            if mods and module not in mods]


def forget(entity_id: int | None = None) -> None:
    if entity_id is None:
        _cache.clear()
    else:
        _cache.pop(entity_id, None)


@transaction.atomic
def set_enabled_modules(*, actor, entity, modules: list[str]):
    """Switch modules on for the entity; their dependencies are added, unknown names refused.
    Installation administrators only (it changes what every user of the entity can do)."""
    from . import audit
    from .permissions import PermissionDenied
    if not getattr(actor, "is_superuser", False):
        raise PermissionDenied("omni.manage_modules")
    allowed = set(optional_modules())
    unknown = sorted(set(modules) - allowed)
    if unknown:
        raise ValidationError({"enabled_modules": [_("Unknown module: %(names)s") % {"names": ", ".join(unknown)}]})
    wanted: set[str] = set()
    for name in modules:
        wanted.update(n for n in _graph().closure(name) if n in allowed)
    before = list(entity.enabled_modules or [])
    removed = set(before) - set(modules)          # an empty list (= all) is a fresh choice
    blocked = sorted(removed & wanted)
    if blocked:
        # Registry RG02: a module stays on while an enabled module depends on it; say which ones.
        msgs = []
        for name in blocked:
            users = sorted(m for m in modules if m != name and name in _graph().closure(m))
            msgs.append(_("%(name)s is required by %(users)s") % {"name": name, "users": ", ".join(users)})
        raise ValidationError({"enabled_modules": msgs})
    entity.enabled_modules = sorted(wanted)
    entity.save(update_fields=["enabled_modules"])
    forget(entity.pk)
    audit.log(actor=actor, action="entity.modules_changed", obj=entity,
              data={"before": before, "after": entity.enabled_modules})
    return entity


def ensure_enabled(module: str, entity_id: int) -> None:
    """For the paths that do not go through the permission engine (own tasks, own calendar…)."""
    if not is_enabled(module, entity_id):
        from .permissions import PermissionDenied
        raise PermissionDenied(f"{module}.module_disabled")


def exclude_disabled(qs, module: str, field: str = "entity_id"):
    off = disabled_entities(module)
    return qs.exclude(**{f"{field}__in": off}) if off else qs
