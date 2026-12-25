"""Lecture et validation des manifestes de modules et d'add-ons (section 9)."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

STATUSES = {"mandatory", "optional", "conditional", "recommended"}
KINDS = {"core", "module", "addon", "country_pack", "compliance_pack"}
EDITIONS = {"community", "cloud"}
SETTING_TYPES = {"boolean", "integer", "decimal", "text", "i18n_text", "choice", "multichoice", "duration",
                 "date", "time", "template", "reference", "json"}
SETTING_LEVELS = ("user", "unit", "entity", "organisation")   # closest first
SEQUENCE_RESETS = {"yearly", "monthly", "never"}


class ManifestError(ValueError):
    pass


@dataclass(frozen=True)
class Manifest:
    name: str
    number: int | None
    kind: str
    version: str
    label: str = ""
    category: str = ""
    requires: tuple[str, ...] = ()
    requires_configured: tuple[str, ...] = ()
    incompatible_with: tuple[str, ...] = ()
    parent: str | None = None          # module parent d'un add-on
    status: str = "optional"           # statut d'un add-on vis-à-vis de son parent
    edition: str = "community"
    becomes_mandatory_when: dict = field(default_factory=dict)
    configuration_checklist: tuple[str, ...] = ()
    permissions: dict = field(default_factory=dict)
    events: dict = field(default_factory=dict)
    settings: tuple[dict, ...] = ()        # parameters P.. (omni-module-builder §3.1)
    sequences: tuple[dict, ...] = ()       # numbering sequences (§3.3)
    reference_data: tuple[str, ...] = ()   # reference lists (§3.2)
    templates: tuple[str, ...] = ()        # document and message templates (§3.4)
    configuration_checks: tuple[str, ...] = ()   # C.. (§3.6)
    scheduled_tasks: tuple[dict, ...] = ()       # {name, command, schedule: "m h dom mon dow"} (Celery beat)
    path: Path | None = None

    @property
    def is_core(self) -> bool:
        return self.kind == "core"

    @property
    def all_requires(self) -> tuple[str, ...]:
        deps = set(self.requires) | set(self.requires_configured)
        if self.parent:
            deps.add(self.parent)
        return tuple(sorted(deps))


def _tuple(value) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    return tuple(value)


def parse_manifest(data: dict, path: Path | None = None) -> Manifest:
    if not isinstance(data, dict):
        raise ManifestError(f"{path}: le manifeste doit être un objet YAML")
    for key in ("name", "version", "kind"):
        if not data.get(key):
            raise ManifestError(f"{path}: clé obligatoire manquante « {key} »")

    kind = data["kind"]
    if kind not in KINDS:
        raise ManifestError(f"{path}: kind « {kind} » invalide ({', '.join(sorted(KINDS))})")
    status = data.get("status", "optional")
    if status not in STATUSES:
        raise ManifestError(f"{path}: status « {status} » invalide")
    edition = data.get("edition", "community")
    if edition not in EDITIONS:
        raise ManifestError(f"{path}: edition « {edition} » invalide")
    if kind == "addon" and not data.get("parent"):
        raise ManifestError(f"{path}: un add-on doit déclarer son module « parent »")

    # Règle open source : un add-on obligatoire ou conditionnel existe toujours en Community.
    if kind == "addon" and status in {"mandatory", "conditional"} and edition != "community":
        raise ManifestError(
            f"{path}: un add-on {status} doit être en édition community (règle open source)"
        )
    if status == "conditional" and not data.get("becomes_mandatory_when"):
        raise ManifestError(f"{path}: un add-on conditionnel doit déclarer becomes_mandatory_when")

    requires = data.get("requires") or {}
    if isinstance(requires, list):
        requires = {"modules": requires}

    settings = tuple(data.get("settings") or ())
    codes: set[str] = set()
    keys = {st.get("key") for st in settings}
    for st in settings:
        where = f"{path}: paramètre « {st.get('key')} »"
        if not st.get("key") or not st.get("code") or "default" not in st:
            raise ManifestError(f"{where}: key, code et default sont obligatoires")
        if st["code"] in codes:
            raise ManifestError(f"{where}: code {st['code']} en double")
        codes.add(st["code"])
        if st.get("type") not in SETTING_TYPES:
            raise ManifestError(f"{where}: type « {st.get('type')} » invalide")
        bad = set(st.get("scope") or ["entity"]) - set(SETTING_LEVELS)
        if bad:
            raise ManifestError(f"{where}: portée inconnue {sorted(bad)}")
        if st["type"] in {"choice", "multichoice"} and not st.get("choices"):
            raise ManifestError(f"{where}: un choix doit déclarer ses valeurs (choices)")
    sequences = tuple(data.get("sequences") or ())
    for sq in sequences:
        if sq.get("setting") not in keys:
            raise ManifestError(f"{path}: séquence « {sq.get('name')} » : paramètre de gabarit inconnu")
        if sq.get("reset", "yearly") not in SEQUENCE_RESETS:
            raise ManifestError(f"{path}: séquence « {sq.get('name')} » : remise à zéro invalide")

    scheduled = tuple(data.get("scheduled_tasks") or ())
    for job in scheduled:
        if not job.get("name") or not job.get("command") or len(str(job.get("schedule", "")).split()) != 5:
            raise ManifestError(f"{path}: tâche planifiée « {job.get('name')} » : name, command et schedule "
                                "(cron à 5 champs) sont obligatoires")

    return Manifest(
        name=data["name"],
        number=data.get("number"),
        kind=kind,
        version=str(data["version"]),
        label=data.get("label", ""),
        category=data.get("category", ""),
        requires=_tuple(requires.get("modules")),
        requires_configured=_tuple(requires.get("configured")),
        incompatible_with=_tuple(data.get("incompatible_with")),
        parent=data.get("parent"),
        status=status,
        edition=edition,
        becomes_mandatory_when=data.get("becomes_mandatory_when") or {},
        configuration_checklist=_tuple(data.get("configuration_checklist")),
        permissions=data.get("permissions") or {},
        events=data.get("events") or {},
        settings=settings,
        sequences=sequences,
        reference_data=_tuple(data.get("reference_data")),
        scheduled_tasks=scheduled,
        templates=_tuple(data.get("templates")),
        configuration_checks=_tuple(data.get("configuration_checks")),
        path=path,
    )


def load_manifest(path: Path) -> Manifest:
    with open(path, encoding="utf-8") as fh:
        return parse_manifest(yaml.safe_load(fh), path)


def discover(*roots: Path) -> dict[str, Manifest]:
    """Trouve tous les omni_manifest.yaml sous les racines données (modules, addons, packs)."""
    found: dict[str, Manifest] = {}
    for root in roots:
        for path in sorted(Path(root).glob("**/omni_manifest.yaml")):
            m = load_manifest(path)
            if m.name in found:
                raise ManifestError(f"Nom en double « {m.name} » : {found[m.name].path} et {path}")
            found[m.name] = m
    return found
