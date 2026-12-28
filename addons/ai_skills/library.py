"""The skills shipped with the add-on: one folder per skill in ./library, a SKILL.md with a YAML front matter
(name, description) and optional reference files the assistant can open.

Origins: Omgbwa Yasse's skills (github.com/omgbwa-yasse/skills, MIT), Anthropic's document skills
(github.com/anthropics/skills: docx, pdf, pptx, xlsx, skill-creator, Apache 2.0, without their scripts:
Omni generates the files itself), humanizer (MIT), Hallmark (MIT, without its scripts and theme
pictures), Impeccable (github.com/pbakaus/impeccable, Apache 2.0, SKILL.md and
reference/ only) and Omni's own `word` and `excel`."""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

ROOT = Path(__file__).parent / "library"
LABELS = {
    "mail-writer": "Courrier et écrits administratifs",
    "redaction-tdr": "Termes de référence (français)",
    "tor-writer": "Termes de référence",
    "guide-pratique-pro": "Guides pratiques et manuels",
    "qms-analysis": "Qualité ISO 9001 (français)",
    "smq-analysis": "Système de management de la qualité",
    "humanizer": "Style naturel (relecture)",
    "word": "Document Word",
    "excel": "Classeur Excel",
    "docx": "Word (Anthropic)",
    "xlsx": "Excel (Anthropic)",
    "pdf": "PDF (Anthropic)",
    "pptx": "Présentation PowerPoint (Anthropic)",
    "skill-creator": "Créer un skill",
    "budget-planner": "Budget",
    "canadian-resume": "CV",
    "decision-memo": "Note de décision",
    "exec-summary": "Synthèse pour la direction",
    "meeting-facilitator": "Réunions",
    "negotiation-prep": "Préparer une négociation",
    "okr-cascader": "Objectifs (OKR)",
    "performance-review": "Évaluation annuelle",
    "presentation-writer": "Présentations",
    "procedure-writer": "Procédures",
    "project-tracker": "Suivi de projet",
    "recruitment-writer": "Recrutement",
    "regulatory-watch": "Veille réglementaire",
    "risk-analysis": "Analyse des risques ISO 31010",
    "stakeholder-mapper": "Parties prenantes",
    "ux-law": "Ergonomie (lois de l'UX)",
    "website-editor": "Éditeur de site web",
    "website-generator": "Générateur de site web",
    "website-design": "Direction artistique de site web",
    "hallmark": "Design de site (Hallmark)",
    "impeccable": "Design d'interface (Impeccable)",
}
# Every folder holding a SKILL.md — administrative writing and documents only, no coding skill.
SKILLS = sorted(p.parent.name for p in ROOT.glob("*/SKILL.md"))
HIDDEN = {"SKILL.md", "LICENSE", "LICENSE.txt", "README.md"}


def _front(text: str) -> tuple[dict, str]:
    text = text.replace("\r\n", "\n")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}, text
    meta: dict[str, str] = {}
    key = None
    for line in m.group(1).splitlines():
        if line[:1] in (" ", "\t") and key:  # folded value (description: >)
            meta[key] = (meta[key] + " " + line.strip()).strip()
        elif ":" in line:
            key, v = line.split(":", 1)
            key = key.strip()
            v = v.strip()
            meta[key] = "" if v in (">", "|", ">-", "|-") else v.strip('"')
    return meta, text[m.end() :]


@cache
def catalog() -> list[dict]:
    out = []
    for code in SKILLS:
        meta, _ = _front((ROOT / code / "SKILL.md").read_text(encoding="utf-8"))
        files = sorted(
            str(p.relative_to(ROOT / code)).replace("\\", "/")
            for p in (ROOT / code).rglob("*")
            if p.is_file() and p.name not in HIDDEN
        )
        out.append(
            {"code": code, "label": LABELS.get(code, code), "description": meta.get("description", ""), "files": files}
        )
    return out


def load(code: str) -> str:
    if code not in SKILLS:
        raise KeyError(code)
    return _front((ROOT / code / "SKILL.md").read_text(encoding="utf-8"))[1]


def read_file(code: str, path: str) -> str:
    if code not in SKILLS:
        raise KeyError(code)
    base = (ROOT / code).resolve()
    target = (base / path).resolve()
    if base not in target.parents or not target.is_file():  # no escape from the skill folder
        raise KeyError(path)
    return target.read_text(encoding="utf-8")


def provider(entity_id: int) -> list:
    """The library as assistant skills (listed in the system prompt, `skill get <code>`, injected by screens)."""
    from modules.ai_assistant.skills import SystemSkill
    from omni.core.activation import is_enabled

    if not is_enabled("ai_skills", entity_id):
        return []
    return [SystemSkill(s["code"], s["description"], load(s["code"])) for s in catalog()]
