"""Module 3 Registry — module sheet (F01). Activation rules RG01–RG02 live in omni/core/activation.py."""
from __future__ import annotations

from django.conf import settings

from omni.core import configuration
from omni.core.activation import is_enabled
from omni.core.settings import specs


def module_sheet(name: str, entity_id: int | None = None) -> dict | None:
    """Everything the registry knows about a loaded module, and its state for the entity."""
    graph = settings.OMNI_GRAPH
    if name not in settings.OMNI_MODULES:
        return None
    m = graph.manifests[name]
    loaded = set(settings.OMNI_MODULES)

    def brief(n: str) -> dict:
        x = graph.manifests[n]
        return {"name": n, "number": x.number, "label": x.label, "kind": x.kind, "loaded": n in loaded,
                "enabled": is_enabled(n, entity_id) if entity_id and n in loaded else None}

    perms = []
    for obj, spec in ((m.permissions or {}).get("objects") or {}).items():
        actions = (spec or {}).get("actions") or {}
        items = actions.items() if isinstance(actions, dict) else ((a, "") for a in actions)
        perms += [{"permission": f"{name}.{a}", "object": obj, "description": str(d or "")} for a, d in items]
    sheet = {
        "name": name, "number": m.number, "label": m.label, "kind": m.kind, "category": m.category,
        "version": m.version, "edition": m.edition, "parent": m.parent, "status": m.status,
        "requires": [brief(n) for n in m.all_requires if n in graph.manifests],
        "closure": [n for n in graph.closure(name) if n != name],
        "dependents": [brief(n) for n in sorted(graph.dependents(name)) if n in loaded],
        "addons": [brief(n) for n, x in sorted(graph.manifests.items()) if x.parent == name],
        "incompatible_with": list(m.incompatible_with),
        "permissions": perms,
        "events": {"emits": list(m.events.get("emits", []) or []),
                   "consumes": list(m.events.get("consumes", []) or [])},
        "settings": [{"key": s.key, "code": s.code, "type": s.type, "label": s.label, "section": s.section}
                     for s in specs(name).values()],
        "scheduled_tasks": [dict(t) for t in m.scheduled_tasks],
        "enabled": None, "configured": None, "checks": [],
    }
    if entity_id:
        checks = configuration.status(name, entity_id)
        sheet.update(enabled=is_enabled(name, entity_id),
                     configured=all(c.ok for c in checks if c.blocking),
                     checks=[c.__dict__ for c in checks])
    return sheet
