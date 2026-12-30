"""Add-on office_slides: .pptx round trip, files made elsewhere, outline, contents refused, templates."""
import base64
import io
import re
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

from addons.office_slides import deck, defaults, pptx_read, pptx_write
from modules.office import services as s
from modules.office.kinds import Context
from modules.office.richtext import from_markdown, to_text
from omni.vertical_testing import client, world

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJ"
                       "AAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
CTX = Context(add=lambda data, mime, name: "/office/x/1",
              read=lambda src: (PNG, "image/png") if src == "/office/x/1" else None)
CHART = {"type": "bar", "rows": [["", "Prévu", "Réalisé"], ["T1", "40", "35,5"], ["T2", "", "55"]]}


def content():
    c = deck.from_markdown("# Projet\n\nLéa\n\n## Plan\n\n- Un **gras**\n- Deux\n  - Sous-point\n\n## Table\n\n"
                           "| A | B |\n| --- | --- |\n| 1 | 2 |")
    c["theme"] = "night"
    c["slides"][1]["notes"] = "À dire"
    c["slides"][1]["elements"] += [
        deck.element("image", (900, 100, 200, 100), 5, src="/office/x/1", alt="Logo"),
        deck.element("shape", (10, 20, 100, 50), 6, shape="ellipse", fill="accent", stroke="#ff0000", rot=30),
        deck.element("shape", (100, 600, 300, 4), 7, shape="line", stroke="accent2"),
        deck.element("chart", (300, 300, 400, 300), 8, chart=CHART)]
    return c


def by(slide, kind):
    return [e for e in slide["elements"] if e["type"] == kind]


def test_round_trip_keeps_texts_tables_pictures_charts_and_places():
    a = content()
    deck.validate(a)
    b = pptx_read.load(pptx_write.dump(a, CTX, "T"), CTX)
    deck.validate(b)
    assert len(b["slides"]) == 3 and b["slides"][1]["notes"] == "À dire" and b["slides"][0]["bg"] == "#111f52"
    for x, y in zip(a["slides"], b["slides"], strict=True):
        assert "\n".join(deck.texts(x)) == "\n".join(deck.texts(y))
    s2 = b["slides"][1]
    body = next(e for e in s2["elements"] if "Sous-point" in to_text(e.get("doc")))
    items = body["doc"]["content"][0]
    assert items["type"] == "bulletList" and items["content"][1]["content"][1]["type"] == "bulletList"
    assert {"type": "bold"} in items["content"][0]["content"][0]["content"][1]["marks"]
    assert (body["x"], body["y"], body["w"], body["h"]) == (80, 180, 1120, 480)
    ellipse = next(e for e in by(s2, "shape") if e["shape"] == "ellipse")
    assert (ellipse["fill"], ellipse["stroke"], ellipse["rot"]) == ("#f2a600", "#ff0000", 30)
    assert any(e["shape"] == "line" for e in by(s2, "shape"))
    # The square picture is centred in its box, as the editor shows it.
    pic = by(s2, "image")[0]
    assert (pic["x"], pic["w"], pic["h"], pic["alt"]) == (950, 100, 100, "Logo")
    assert by(s2, "chart")[0]["chart"] == {"type": "bar", "rows": [["", "Prévu", "Réalisé"], ["T1", "40", "35,5"],
                                                                   ["T2", "", "55"]]}
    table = b["slides"][2]["elements"][-1]["doc"]["content"][0]
    assert table["type"] == "table" and table["content"][0]["content"][0]["type"] == "tableHeader"


def test_file_made_elsewhere_in_another_format():
    p = Presentation()                                   # 4:3
    one = p.slides.add_slide(p.slide_layouts[1])
    one.shapes.title.text = "Titre"
    one.placeholders[1].text = "Premier\nSecond"
    box = one.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1), Inches(1), Inches(2), Inches(1))
    box.fill.solid()
    box.fill.fore_color.rgb = RGBColor(1, 2, 3)
    box.text_frame.text = "Boîte"
    box.text_frame.paragraphs[0].runs[0].font.size = Pt(20)
    group = one.shapes.add_group_shape()
    group.shapes.add_textbox(Inches(5), Inches(5), Inches(1), Inches(1)).text_frame.text = "Dans un groupe"
    out = io.BytesIO()
    p.save(out)
    s1 = pptx_read.load(out.getvalue(), CTX)["slides"][0]
    title = next(e for e in s1["elements"] if e.get("role") == "title")
    body = next(e for e in s1["elements"] if e.get("role") == "body")
    assert to_text(title["doc"]) == "Titre" and title["size"] > body["size"] > 15
    assert body["doc"]["content"][0]["type"] == "bulletList" and len(body["doc"]["content"][0]["content"]) == 2
    shape = by(s1, "shape")[0]
    # 10 × 7.5 inches fitted in height: 96 pixels per inch, bands on both sides.
    assert (shape["shape"], shape["fill"], shape["x"], shape["y"], shape["w"]) == ("round", "#010203", 256, 96, 192)
    assert any("groupe" in to_text(e.get("doc")) and (e["x"], e["y"]) == (640, 480) for e in s1["elements"])


@pytest.mark.parametrize("bad", [
    {}, {"slides": []}, {"slides": [{"elements": [{"type": "video", "x": 0, "y": 0, "w": 1, "h": 1}]}]},
    {"slides": [{"elements": [{"type": "text", "x": "0", "y": 0, "w": 1, "h": 1}]}]},
    {"slides": [{"elements": [{"type": "shape", "x": 0, "y": 0, "w": 1, "h": 1, "fill": "url(https://x)"}]}]},
    {"slides": [{"elements": [{"type": "image", "x": 0, "y": 0, "w": 1, "h": 1, "src": "https://x/y.png"}]}]}])
def test_unusable_contents_are_refused(bad):
    with pytest.raises(ValueError):
        deck.validate(bad)


def test_themes_are_the_ones_of_the_editor():
    src = Path("frontend/src/components/office/slides/model.ts").read_text(encoding="utf-8")
    for code, t in deck.THEMES.items():
        block = re.search(rf'code: "{code}",(.*?)\}}', src, re.S)[1]
        assert dict(re.findall(r'(\w+): "([^"]*)"', block)).items() >= t.items(), code


def test_markdown_export():
    md = deck.to_markdown(content())
    assert "## Plan" in md and "- Un **gras**" in md and "> À dire" in md
    assert from_markdown(md)


@pytest.mark.django_db
def test_import_and_export_through_the_office():
    w = world("office", "office_slides")
    d = s.receive(actor=w.manager, entity_id=w.a.pk,
                  file=SimpleUploadedFile("projet.pptx", pptx_write.dump(content(), CTX, "T")))
    assert (d.kind, d.name) == ("slides", "projet") and "Sous-point" in d.text and d.assets.count() == 1
    r = client(w.manager).get(f"/api/v1/office/doc/{d.pk}/export/pptx")
    assert r.status_code == 200 and len(Presentation(io.BytesIO(r.content)).slides) == 3


@pytest.mark.django_db
def test_defaults_are_idempotent_and_valid():
    w = world("office", "office_slides")
    defaults.install(w.a)
    assert defaults.install(w.a) == 0
    from modules.office.models import Template
    rows = Template.objects.filter(entity=w.a, kind="slides")
    assert rows.count() == 3
    for t in rows:
        deck.validate(t.content)
