"""Writing skills: catalogue, loading, safe reference files, real Word / Excel files, owner-only download."""

from __future__ import annotations

import io
import zipfile

import pytest
from openpyxl import load_workbook

from addons.ai_skills import ai_tools as t
from addons.ai_skills import library, writers
from modules.ai_assistant.tests.test_ai import org  # noqa: F401
from omni import ai_tools
from omni.core.activation import set_enabled_modules
from omni.vertical_testing import client


@pytest.fixture
def on(org):  # noqa: F811
    from django.contrib.auth import get_user_model

    root = get_user_model().objects.create_superuser("root-skills", "root@example.invalid", "x")
    if org.entity.enabled_modules:
        set_enabled_modules(actor=root, entity=org.entity, modules=[*org.entity.enabled_modules, "ai_skills"])
    return org


def test_catalogue_is_writing_only_and_loads():
    codes = [s["code"] for s in library.catalog()]
    assert codes == library.SKILLS and "mail-writer" in codes and not any("code" in c for c in codes)
    assert "Professional and administrative writing" in library.load("mail-writer")
    assert len(library.read_file("mail-writer", "references/french-administrative.md")) > 500
    with pytest.raises(KeyError):
        library.read_file("mail-writer", "../../models.py")  # no escape from the skill folder
    assert {"skills_list", "skill_load", "skill_file", "document_word", "document_excel"} <= {
        x.name for x in ai_tools.all_tools()
    }


def test_word_file_is_a_real_docx():
    data = writers.docx(
        "Note de service",
        "# Note de service\n\n**Objet** : horaires\n\n- point 1\n1. étape\n\n"
        "| Nom | Date |\n|---|---|\n| Ngo | 24/12 |\n\n---\nFin",
    )
    z = zipfile.ZipFile(io.BytesIO(data))
    assert {"[Content_Types].xml", "word/document.xml", "word/styles.xml", "word/numbering.xml"} <= set(z.namelist())
    xml = z.read("word/document.xml").decode()
    assert "<w:tbl>" in xml and "Objet" in xml and 'w:type="page"' in xml and '<w:numId w:val="1"/>' in xml


def test_excel_file_and_owner_only_download(on):
    out = t.document_excel(
        user=on.user,
        entity_id=on.entity.pk,
        title="Budget 2027",
        sheets=[{"name": "Budget", "rows": [["Poste", "Montant"], ["Voirie", 1200], ["Total", "=SUM(B2:B2)"]]}],
    )
    assert out["file"] == "Budget 2027.xlsx" and out["link"].startswith("/assistant/files/")
    pk = out["link"].rsplit("/", 1)[1]
    res = client(on.user).get(f"/api/v1/ai_skills/files/{pk}")
    assert res.status_code == 200 and "attachment" in res["Content-Disposition"]
    ws = load_workbook(io.BytesIO(res.content))["Budget"]
    assert ws["A1"].font.b and ws["B2"].value == 1200 and ws["B3"].value == "=SUM(B2:B2)" and ws.freeze_panes == "A2"
    assert client(on.admin).get(f"/api/v1/ai_skills/files/{pk}").status_code == 404  # a colleague cannot


def test_pdf_and_powerpoint_files(on):
    from pptx import Presentation

    deck = writers.pptx("Bilan 2026", [{"title": "Résultats", "bullets": ["Recettes +12 %", "  dont taxes"]}], "DAF")
    prs = Presentation(io.BytesIO(deck))
    assert len(prs.slides) == 2 and prs.slides[1].shapes.title.text == "Résultats"
    assert (
        writers._plain("# Objet\n\n- **un** point\n| a | b |\n|---|---|\n| 1 | 2 |")
        == "OBJET\n\n• un point\na   b\n1   2"
    )
    assert writers.pdf(on.entity.pk, "Lettre", "# Objet\n\nMonsieur, é à ç").startswith(b"%PDF")
    out = t.document_powerpoint(user=on.user, entity_id=on.entity.pk, title="Bilan", slides=[{"title": "A"}])
    assert out["file"] == "Bilan.pptx" and "archived" not in out


def test_generated_file_is_filed_in_the_chosen_heading(on, monkeypatch):
    from django.core.exceptions import ValidationError

    from addons.ai_skills import archive
    from addons.ai_skills.models import GeneratedFile

    monkeypatch.setattr(archive, "headings", lambda eid: [{"id": 7, "label": "1.2 Courrier"}])
    monkeypatch.setattr(archive, "is_enabled", lambda module, eid: True)
    with pytest.raises(ValidationError):
        archive.set_folder(user=on.user, entity_id=on.entity.pk, node_id=99)  # not a heading of the plan
    archive.set_folder(user=on.user, entity_id=on.entity.pk, node_id=7)
    filed = {}

    def fake_file_document(**kw):
        filed.update(kw)
        return type("Doc", (), {"pk": 321})()

    import modules.archives.services.archive as arch

    monkeypatch.setattr(arch, "file_document", fake_file_document)
    out = t.document_word(user=on.user, entity_id=on.entity.pk, title="Note", markdown="Texte")
    assert out["archived"] == "/archives/321" and filed["node_id"] == 7 and filed["upload"].name == "Note.docx"
    assert GeneratedFile.objects.get(name="Note.docx").document_id == "321"
    rows = client(on.user).get("/api/v1/ai_skills/files").json()["data"]
    assert rows[0]["archived"] == "/archives/321"
