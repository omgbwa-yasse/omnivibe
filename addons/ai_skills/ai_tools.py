"""AI tools of the « writing skills » add-on: list and load a skill, open its reference files, make Word / Excel."""

from __future__ import annotations

import re

from omni.ai_tools import Tool, register
from omni.core.activation import is_enabled

from . import archive, library, writers
from .models import GeneratedFile

NAME = "ai_skills"


def _on(entity_id: int) -> None:
    if not is_enabled(NAME, entity_id):
        raise PermissionError("Les compétences de rédaction ne sont pas activées pour cette entité.")


def skills_list(*, user, entity_id: int) -> dict:
    _on(entity_id)
    return {
        "skills": [
            {"code": s["code"], "label": s["label"], "use_when": s["description"][:400], "reference_files": s["files"]}
            for s in library.catalog()
        ],
        "how": "Call skill_load with the code before writing; open a reference with skill_file if the skill says so.",
    }


def skill_load(*, user, entity_id: int, code: str) -> dict:
    _on(entity_id)
    try:
        return {"code": code, "instructions": library.load(code)}
    except KeyError:
        return {"error": f"Unknown skill {code}. Call skills_list."}


def skill_file(*, user, entity_id: int, code: str, path: str) -> dict:
    _on(entity_id)
    try:
        return {"code": code, "path": path, "content": library.read_file(code, path)[:60000]}
    except KeyError:
        return {"error": f"No file {path} in skill {code}."}


def _save(user, entity_id: int, title: str, ext: str, mime: str, data: bytes) -> dict:
    base = re.sub(r"[^\w\- ]+", "", title or "document").strip()[:120] or "document"
    f = GeneratedFile.objects.create(entity_id=entity_id, user=user, name=f"{base}.{ext}", mime=mime, data=data)
    out = {"file": f.name, "link": f"/assistant/files/{f.pk}"}
    error = archive.file(f)
    if f.document_id:
        out["archived"] = f"/archives/{f.document_id}"
        out["say"] = (
            f"Give the user both links as markdown: [{f.name}](/assistant/files/{f.pk}) and "
            f"[classé dans l'archivage](/archives/{f.document_id})"
        )
    else:
        out["say"] = f"Give the user this link as a markdown link: [{f.name}](/assistant/files/{f.pk})"
        if error:
            out["not_archived"] = error
    return out


def document_word(*, user, entity_id: int, title: str, markdown: str) -> dict:
    _on(entity_id)
    return _save(user, entity_id, title, "docx", writers.DOCX, writers.docx(title, markdown))


def document_excel(*, user, entity_id: int, title: str, sheets: list) -> dict:
    _on(entity_id)
    return _save(user, entity_id, title, "xlsx", writers.XLSX, writers.xlsx(sheets))


def document_pdf(*, user, entity_id: int, title: str, markdown: str) -> dict:
    _on(entity_id)
    if not is_enabled("documents", entity_id):
        return {"error": "Le module Documents (121) n'est pas activé : proposez un fichier Word."}
    return _save(user, entity_id, title, "pdf", writers.PDF, writers.pdf(entity_id, title, markdown))


def document_powerpoint(*, user, entity_id: int, title: str, slides: list, subtitle: str = "") -> dict:
    _on(entity_id)
    return _save(user, entity_id, title, "pptx", writers.PPTX, writers.pptx(title, slides, subtitle))


def register_tools() -> None:
    names = ", ".join(f"{s} ({library.LABELS.get(s, s)})" for s in library.SKILLS)
    register(
        Tool(
            name="skills_list",
            module=NAME,
            access="read",
            description="Administrative writing skills available: " + names + ". Call it (then skill_load) "
            "before writing a letter, memo, minutes, report, terms of reference, guide, quality document, "
            "or a Word / Excel / PDF / PowerPoint file.",
            parameters={"type": "object", "properties": {}},
            handler=skills_list,
        )
    )
    register(
        Tool(
            name="skill_load",
            module=NAME,
            access="read",
            description="Load the full instructions of a writing skill by its code, and follow them.",
            parameters={"type": "object", "properties": {"code": {"type": "string"}}, "required": ["code"]},
            handler=skill_load,
        )
    )
    register(
        Tool(
            name="skill_file",
            module=NAME,
            access="read",
            description="Open a reference file of a skill (path as listed by skills_list).",
            parameters={
                "type": "object",
                "properties": {"code": {"type": "string"}, "path": {"type": "string"}},
                "required": ["code", "path"],
            },
            handler=skill_file,
        )
    )
    register(
        Tool(
            name="document_word",
            module=NAME,
            access="read",
            description="Create a downloadable Word (.docx) file from Markdown (# headings, lists, **bold**, "
            "| tables |, --- for a page break). Returns the link to give to the user.",
            parameters={
                "type": "object",
                "properties": {"title": {"type": "string"}, "markdown": {"type": "string"}},
                "required": ["title", "markdown"],
            },
            handler=document_word,
        )
    )
    register(
        Tool(
            name="document_excel",
            module=NAME,
            access="read",
            description="Create a downloadable Excel (.xlsx) file. sheets = [{name, rows: [[header...], "
            "[values...]]}]; numbers as numbers, formulas start with '='. Returns the link.",
            parameters={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "sheets": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "rows": {"type": "array", "items": {"type": "array"}},
                            },
                        },
                    },
                },
                "required": ["title", "sheets"],
            },
            handler=document_excel,
        )
    )
    register(
        Tool(
            name="document_pdf",
            module=NAME,
            access="read",
            description="Create a downloadable PDF (A4, the entity's letterhead and mandatory mentions) from "
            "Markdown: letters, notes, certificates. Returns the link to give to the user.",
            parameters={
                "type": "object",
                "properties": {"title": {"type": "string"}, "markdown": {"type": "string"}},
                "required": ["title", "markdown"],
            },
            handler=document_pdf,
        )
    )
    register(
        Tool(
            name="document_powerpoint",
            module=NAME,
            access="read",
            description="Create a downloadable PowerPoint (.pptx, 16:9) deck: a title slide, then slides = "
            "[{title, bullets: [...], notes}] (indent a bullet with two spaces for a sub-point). Returns the link.",
            parameters={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "subtitle": {"type": "string"},
                    "slides": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "title": {"type": "string"},
                                "bullets": {"type": "array", "items": {"type": "string"}},
                                "notes": {"type": "string"},
                            },
                        },
                    },
                },
                "required": ["title", "slides"],
            },
            handler=document_powerpoint,
        )
    )
