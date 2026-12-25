"""Module 140 AI gateway: every module reached by the AI with the user's rights, and a lean exchange with the
model (docs/02-fonctionnalites.md, RG01–RG08)."""

from __future__ import annotations

import fnmatch
from functools import cache

from omni.core.activation import is_enabled
from omni.core.permissions import permissions_in
from omni.core.settings import get_setting

from . import catalog as c

M = "ai_gateway"


def setting(key: str, entity_id: int):
    return get_setting(M, key, entity=entity_id)


def active(entity_id: int) -> bool:
    return bool(entity_id) and is_enabled(M, entity_id)


@cache
def manifest_perms(module: str) -> tuple[str, ...]:
    """Permissions a module declares in its manifest (`module.action`)."""
    from django.apps import apps
    for cfg in apps.get_app_configs():
        if cfg.name.split(".")[-1] == module and getattr(cfg, "manifest", None):
            objects = (getattr(cfg.manifest, "permissions", None) or {}).get("objects", {}) or {}
            return tuple(sorted({f"{module}.{a}" for o in objects.values() for a in (o.get("actions") or {})}))
    return ()


def visible(user, module: str, entity_id: int) -> bool:
    """RG02: a module is shown to the AI if it is on for the entity and the user holds one of its rights there
    (a module without declared rights is shown; its views still decide). The views decide every call (RG01)."""
    if not is_enabled(module, entity_id):
        return False
    perms = list(manifest_perms(module))
    return not perms or bool(permissions_in(user, entity_id, perms))


def simulable(path: str, entity_id: int) -> bool:
    """RG04: actions with effects outside the database (P04 patterns) are previewed without being run."""
    patterns = [p.strip() for p in str(setting("no_dry_run", entity_id)).split(",") if p.strip()]
    low = path.lower().replace("_", "-")
    return not any(fnmatch.fnmatch(low, p.lower().replace("_", "-")) for p in patterns)


class GatewayCatalog:
    """The catalog module 139 uses besides the vertical kit (engine.set_catalog)."""

    def resources(self):
        return c.catalog()[0]

    def routes(self):
        return c.catalog()[1]

    def visible(self, user, module: str, entity_id: int) -> bool:
        return active(entity_id) and visible(user, module, entity_id)

    def module_of_path(self, path: str) -> str:
        module = c.module_of_path(path)
        return "" if module in c.SKIP_MODULES else module

    def call_path(self, user, entity_id: int, method: str, path: str, **kw):
        return c.call_path(user, entity_id, method, path, **kw)

    def simulable(self, path: str, entity_id: int) -> bool:
        return simulable(path, entity_id)


# ── Lean exchange with the model (RG06, RG07) ─────────────────────────────────────────────────
RULES = (
    "You act in Omni for the connected user, with their rights only, through the tools `omni` (read) and "
    "`omni_write` (changes; the user confirms each call). Command language: `help`, `help <module>`, "
    "`help <module>/<resource>`, `ls`, `get`, `count`, `find`, `new`, `set`, `do`, `call`. Put several "
    "commands in one call, one per line. Never invent an id or a field: look it up. Cite every record you "
    "read, create or change as @module/resource/id (the screen turns it into a link). A line [page: …] "
    "at the start of a message is the screen the user is looking at. Answer in the user's language, briefly.")


def addendum(entity_id: int) -> str:
    return RULES if active(entity_id) and setting("system_rules", entity_id) else ""


def shape(entity_id: int, messages: list[dict]) -> list[dict]:
    """RG06: tool results before the last user message are cut to P03 characters: the model already used
    them; the last ones (P02) stay whole."""
    if not active(entity_id):
        return messages
    keep, size = int(setting("keep_results", entity_id)), int(setting("old_result_chars", entity_id))
    last_user = max((i for i, m in enumerate(messages) if m.get("role") == "user"), default=-1)
    tools = [i for i, m in enumerate(messages) if m.get("role") == "tool" and i < last_user]
    old = set(tools[: max(len(tools) - keep, 0)]) if last_user >= 0 else set()
    out = []
    for i, m in enumerate(messages):
        if i in old and len(m.get("content") or "") > size:
            m = {**m, "content": m["content"][:size] + f"… [{len(m['content']) - size} chars cut]"}
        out.append(m)
    return out
