"""Keep the vertical modules' manifests and reference docs in step with their code.

    python tools/sync_vertical.py [module ...]

For each module built on omni.vertical it rewrites, below the marker line, the generated part
of omni_manifest.yaml (permissions per object, events emitted) and writes docs/05-etats.md
(state tables) and docs/06-classes.md (data dictionary) and docs/api.md from the code itself,
so manifest, documentation and code cannot drift apart (contract test: omni.vertical_testing).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "omni.settings")

import django  # noqa: E402

django.setup()

import yaml  # noqa: E402
from django.apps import apps  # noqa: E402
from django.urls import get_resolver  # noqa: E402

from omni.vertical import EVENTS, REGISTRY
from omni.vertical_apps import VerticalConfig  # noqa: E402

MARKER = "# ── Généré par tools/sync_vertical.py : ne pas modifier à la main ──"
VERBS = {"view": "Consulter", "add": "Créer", "change": "Modifier, archiver"}


def perms_of(module: str) -> dict:
    objects: dict[str, dict] = {}
    for r in REGISTRY[module]:
        name = r.model.__name__
        actions = {f"{v}_{r.model_name}": f"{label} ({r.label})" for v, label in VERBS.items()}
        if r.workflow:
            for action, t in r.workflow.transitions.items():
                actions.setdefault(t.perm, f"Transition « {action} »")
        for p in r.action_perms:
            actions.setdefault(p, f"Action « {p} »")
        objects[name] = {"actions": actions}
    objects.setdefault("Module", {"actions": {}})["actions"]["admin"] = "Administrer la configuration"
    return objects


def states_doc(module: str) -> str:
    out = [f"# États — module {module}\n", "Généré depuis `workflows.py`. Toute transition passe par "
           "`omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement "
           "après commit.\n"]
    for r in REGISTRY[module]:
        if not r.workflow:
            continue
        w = r.workflow
        out.append(f"\n## {r.model.__name__}\n\n```mermaid\nstateDiagram-v2")
        field = r.model._meta.get_field(w.field)
        out.append(f"  [*] --> {field.default}")
        for action, t in w.transitions.items():
            for src in t.sources:
                out.append(f"  {src} --> {t.target} : {action}")
        for final in getattr(r.model, "FINAL", ()):
            out.append(f"  {final} --> [*]")
        out.append("```\n\n| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |")
        out.append("|---|---|---|---|---|---|---|---|")
        for action, t in w.transitions.items():
            out.append(f"| {action} | {', '.join(t.sources)} | {t.target} | `{module}.{t.perm}` | "
                       f"{t.event or '—'} | {'oui' if t.reason else '—'} | "
                       f"{w.guards[action].__name__ if action in w.guards else '—'} | "
                       f"{w.effects[action].__name__ if action in w.effects else '—'} |")
        finals = getattr(r.model, "FINAL", ())
        out.append(f"\nÉtats finaux (objet verrouillé, archivable) : {', '.join(finals) or '—'}. "
                   "Toute autre transition est interdite (409).")
    return "\n".join(out) + "\n"


def classes_doc(app) -> str:
    out = [f"# Dictionnaire de données — {app.manifest.label}\n", "Généré depuis `models.py`.\n"]
    for model in app.get_models():
        out.append(f"\n## {model.__name__} — {model._meta.verbose_name}\n")
        out.append("| Champ | Type | Obligatoire | Défaut | Relation | Description |\n|---|---|---|---|---|---|")
        for f in model._meta.fields:
            default = f.default if f.has_default() and not callable(f.default) else ""
            rel = f.related_model._meta.label if f.is_relation and f.related_model else ""
            req = "non" if (f.blank or f.null or f.has_default()) else "oui"
            out.append(f"| {f.name} | {f.get_internal_type()} | {req} | {default} | {rel} | "
                       f"{f.verbose_name} {('— ' + str(f.help_text)) if f.help_text else ''} |")
        for c in model._meta.constraints:
            out.append(f"\nContrainte `{c.name}`.")
    return "\n".join(out) + "\n"


def api_doc(module: str) -> str:
    out = [f"# API REST — module {module}\n", "Préfixe `/api/v1/`. Liste : `GET` (filtres, `ordering`, "
           "`limit`, `offset`, `archived=true`), création : `POST`, fiche : `GET/PATCH`, suppression refusée "
           "(archiver : `POST …/{id}/archive`, `…/restore`). Schéma pour l'interface : "
           f"`GET /api/v1/vertical/{module}/schema`.\n",
           "| Ressource | Endpoint | Filtres | Transitions (POST …/{id}/<action>) | Actions |", "|---|---|---|---|---|"]
    for r in REGISTRY[module]:
        out.append(f"| {r.label} | `{r.endpoint}` | {', '.join(sorted(r.filters))} | "
                   f"{', '.join(r.workflow.transitions) if r.workflow else '—'} | {', '.join(r.actions) or '—'} |")
    out.append("\n## Événements émis\n")
    out += [f"- `{e}`" for e in sorted(EVENTS.get(module, ()))]
    return "\n".join(out) + "\n"


def sync(app) -> None:
    module = app.manifest.name
    path = Path(app.path) / "omni_manifest.yaml"
    head = path.read_text(encoding="utf-8").split(MARKER)[0].rstrip() + "\n"
    generated = {"permissions": {"objects": perms_of(module), "separation_of_duties": []},
                 "events": {"emits": sorted(EVENTS.get(module, ())), "consumes": []}}
    existing = yaml.safe_load(head) or {}
    if "events" in existing:
        generated["events"]["consumes"] = (existing.get("events") or {}).get("consumes", [])
        raise SystemExit(f"{path}: remove the hand-written events: section (it is generated)")
    body = yaml.safe_dump(generated, allow_unicode=True, sort_keys=False, width=120)
    path.write_text(f"{head}{MARKER}\n{body}", encoding="utf-8")
    docs = Path(app.path) / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "05-etats.md").write_text(states_doc(module), encoding="utf-8")
    (docs / "06-classes.md").write_text(classes_doc(app), encoding="utf-8")
    (docs / "api.md").write_text(api_doc(module), encoding="utf-8")
    print(f"{module}: manifest and docs synced")


if __name__ == "__main__":
    get_resolver().url_patterns  # load every module's urls (fills REGISTRY)
    wanted = set(sys.argv[1:])
    for app in apps.get_app_configs():
        if isinstance(app, VerticalConfig) and app.manifest.name in REGISTRY and (
                not wanted or app.manifest.name in wanted):
            sync(app)
