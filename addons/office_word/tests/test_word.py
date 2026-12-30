"""Add-on office_word: .docx export and import, round trip, damaged files."""
import base64
import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from docx import Document as Docx

from addons.office_word import docx_read, docx_write
from modules.office import services as s
from modules.office.kinds import Context
from modules.office.richtext import from_markdown, to_text
from omni.testing import PositionFactory, holder
from omni.vertical import BusinessRuleError
from omni.vertical_testing import client, module_perms, world

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJ"
                       "AAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
CTX = Context(add=lambda data, mime, name: "/x/1", read=lambda src: (PNG, "image/png") if src == "/x/1" else None)


def text(t, *marks):
    return {"type": "text", "text": t, **({"marks": list(marks)} if marks else {})}


def cell(t, kind="tableCell", **attrs):
    return {"type": kind, "attrs": {"colspan": 1, "rowspan": 1, **attrs},
            "content": [{"type": "paragraph", "content": [text(t)]}]}


CONTENT = {"type": "doc", "page": {"size": "A5", "orientation": "landscape", "margin": 20, "header": "Haut",
                                   "footer": "Bas"}, "content": [
    {"type": "heading", "attrs": {"level": 2}, "content": [text("Titre")]},
    {"type": "paragraph", "attrs": {"textAlign": "center"}, "content": [
        text("gras", {"type": "bold"}),
        text(" rouge", {"type": "textStyle", "attrs": {"color": "#b91c1c", "fontSize": "14pt",
                                                       "fontFamily": "Georgia"}}),
        text(" lien", {"type": "link", "attrs": {"href": "https://example.org/"}})]},
    {"type": "bulletList", "content": [
        {"type": "listItem", "content": [
            {"type": "paragraph", "content": [text("a")]},
            {"type": "orderedList", "content": [
                {"type": "listItem", "content": [{"type": "paragraph", "content": [text("a1")]}]}]}]},
        {"type": "listItem", "content": [{"type": "paragraph", "content": [text("b")]}]}]},
    {"type": "taskList", "content": [
        {"type": "taskItem", "attrs": {"checked": True}, "content": [{"type": "paragraph", "content": [text("ok")]}]},
        {"type": "taskItem", "attrs": {"checked": False}, "content": [{"type": "paragraph", "content": [text("non")]}]},
    ]},
    {"type": "table", "content": [
        {"type": "tableRow", "content": [cell("A", "tableHeader"), cell("B", "tableHeader")]},
        {"type": "tableRow", "content": [cell("large", colspan=2)]}]},
    {"type": "image", "attrs": {"src": "/x/1", "alt": "logo", "width": 60}},
    {"type": "pageBreak"},
    {"type": "paragraph", "content": [text("fin")]},
]}


def test_round_trip_keeps_structure_and_format():
    back = docx_read.load(docx_write.dump(CONTENT, CTX, "T"), CTX)
    assert back["page"] == CONTENT["page"]
    kinds = [n["type"] for n in back["content"] if n != {"type": "paragraph"}]
    assert kinds == ["heading", "paragraph", "bulletList", "taskList", "table", "image", "pageBreak", "paragraph"]
    para = back["content"][1]
    assert para["attrs"]["textAlign"] == "center"
    marks = {m["type"]: m.get("attrs") for n in para["content"] for m in n["marks"]}
    assert marks["textStyle"] == {"color": "#b91c1c", "fontSize": "14pt", "fontFamily": "Georgia"}
    assert marks["link"]["href"] == "https://example.org/" and "bold" in marks
    lst = back["content"][2]["content"]
    assert len(lst) == 2 and lst[0]["content"][1]["type"] == "orderedList"
    assert [i["attrs"]["checked"] for i in back["content"][3]["content"]] == [True, False]
    table = next(n for n in back["content"] if n["type"] == "table")
    assert table["content"][0]["content"][0]["type"] == "tableHeader"
    assert table["content"][1]["content"][0]["attrs"]["colspan"] == 2
    image = next(n for n in back["content"] if n["type"] == "image")
    assert image["attrs"]["width"] == 60


def test_each_ordered_list_starts_at_one():
    d = Docx(io.BytesIO(docx_write.dump(from_markdown("1. a\n2. b\n\ntexte\n\n1. c"), CTX, "T")))
    nums = [p._p.pPr.numPr.numId.val for p in d.paragraphs if p.style.name == "List Number"]
    assert nums[0] == nums[1] != nums[2]


def test_control_characters_never_break_the_file():
    content = {"type": "doc", "content": [{"type": "paragraph", "content": [text("a\x0bb\x00")]}]}
    out = docx_write.dump(content, CTX, "T")
    assert to_text(docx_read.load(out, CTX)) == "ab"


@pytest.mark.django_db
def test_upload_edit_and_export():
    w = world("office", "office_word")
    user = holder(PositionFactory(unit=w.unit), *module_perms("office"))
    api = client(user)
    f = SimpleUploadedFile("Contrat.docx", docx_write.dump(CONTENT, CTX, "T"))
    r = api.post(f"/api/v1/office/upload?entity={w.a.pk}", {"file": f}).json()
    assert r["kind"] == "word" and r["name"] == "Contrat"
    out = api.get(f"/api/v1/office/doc/{r['id']}/export/docx")
    assert out.status_code == 200 and "Titre" in [p.text for p in Docx(io.BytesIO(out.content)).paragraphs]
    # A damaged file is kept as it is; opening it says why it cannot be edited.
    d = s.receive(actor=user, entity_id=w.a.pk, file=SimpleUploadedFile("faux.docx", b"PK nope"))
    assert d.kind == "file" and d.name == "faux.docx"
    with pytest.raises(BusinessRuleError, match="RG09"):
        s.open_in_editor(d, user)


@pytest.mark.django_db
def test_defaults_are_idempotent():
    from addons.office_word.defaults import install
    assert install(world("office", "office_word").a) == 0
