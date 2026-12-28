import io

import pytest
from PIL import Image, ImageDraw

from addons.bulk_scanning import services as s
from addons.bulk_scanning.models import Batch, BatchDocument
from modules.archives.models import Document
from modules.archives.tests.conftest import records  # noqa: F401
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def _page(text: str) -> Image.Image:
    img = Image.new("RGB", (620, 877), "white")
    draw = ImageDraw.Draw(img)
    draw.text((60, 80), text, fill="black")
    for y in range(140, 700, 24):  # lines of text
        draw.rectangle((60, y, 560, y + 6), fill="black")
    return img


def _scan(*pages) -> bytes:
    out = io.BytesIO()
    pages[0].save(out, format="PDF", save_all=True, append_images=list(pages[1:]), resolution=75)
    return out.getvalue()


def _sheet(title: str) -> Image.Image:
    import pypdfium2 as pdfium
    return pdfium.PdfDocument(s.separator_sheet(title))[0].render(scale=0.5).to_pil()


def test_qr_separation_titles_and_filing(records):  # noqa: F811
    batch = Batch.objects.create(entity=records.hall, name="Courrier 27/12", node=records.mail_node)
    data = _scan(_page("Lettre A p1"), _page("Lettre A p2"), _sheet("Facture SONEL"), _page("Facture p1"))
    made = s.add_file(batch, actor=records.agent, name="scan.pdf", data=data, mime="application/pdf")
    assert [(d.title, d.pages) for d in made] == [("Courrier 27/12 — 001", 2), ("Facture SONEL", 1)]
    assert Document.objects.filter(source_type="bulk_scanning").count() == 2
    batch.refresh_from_db()
    assert batch.pages == 4 and batch.documents == 2 and not batch.errors


def test_blank_separation_and_closed_batch(records):  # noqa: F811
    batch = Batch.objects.create(entity=records.hall, name="Lot", node=records.mail_node, separator="blank")
    blank = Image.new("RGB", (620, 877), "white")
    made = s.add_file(batch, actor=records.agent, name="x.pdf", mime="application/pdf",
                      data=_scan(_page("A"), blank, _page("B"), _page("B2")))
    assert [d.pages for d in made] == [1, 2]
    s.close(batch)
    with pytest.raises(RuleError):
        s.add_file(batch, actor=records.agent, name="y.pdf", data=_scan(_page("C")), mime="application/pdf")
    assert BatchDocument.objects.count() == 2


def test_refused_document_reported(records):  # noqa: F811
    batch = Batch.objects.create(entity=records.hall, name="Lot", node=records.mail_node, separator="file")
    s.add_file(batch, actor=records.reader, name="z.pdf", data=_scan(_page("x")), mime="application/pdf")
    batch.refresh_from_db()
    assert batch.documents == 0 and batch.errors[0]["file"] == "z.pdf"
