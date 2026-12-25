"""Add-on archives_fulltext: extraction, RG01–RG04."""

import io
import zipfile
import zlib

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from addons.archives_fulltext import extract as ex
from addons.archives_fulltext import services as s
from addons.archives_fulltext.models import DocumentText
from modules.archives.services import archive as svc
from modules.archives.tests.conftest import records  # noqa: F401 — fixture reused
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def pdf_bytes(text: str) -> bytes:
    stream = zlib.compress(f"BT /F1 12 Tf 72 712 Td ({text}) Tj ET".encode())
    head = f"1 0 obj<< /Length {len(stream)} /Filter /FlateDecode >>stream\n".encode()
    return b"%PDF-1.4\n" + head + stream + b"\nendstream\nendobj\ntrailer<<>>\n%%EOF\n"


def docx_bytes(text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr(
            "word/document.xml", f"<w:document><w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>"
        )
    return buf.getvalue()


def test_extractors():
    assert "convention de bail" in ex.extract(pdf_bytes("convention de bail"), "application/pdf")
    assert ex.extract(docx_bytes("Procès-verbal du conseil"), DOCX) == "Procès-verbal du conseil"
    assert ex.extract(b"<p>Bonjour &amp; merci</p><script>x()</script>", "text/html") == "Bonjour & merci"
    with pytest.raises(ex.Unsupported):
        ex.extract(b"\x89PNG", "image/png")


def test_rg01_indexed_on_filing_and_new_version(records, django_capture_on_commit_callbacks):  # noqa: F811
    with django_capture_on_commit_callbacks(execute=True):
        d = records.file(
            upload=SimpleUploadedFile("bail.pdf", pdf_bytes("loyer du marché central"), content_type="application/pdf")
        )
    t = DocumentText.objects.get(document=d)
    assert t.state == "ok" and "marché central" in t.text and t.version == 1
    with django_capture_on_commit_callbacks(execute=True):
        svc.add_version(
            document=d,
            actor=records.agent,
            upload=SimpleUploadedFile("bail.pdf", pdf_bytes("avenant au bail"), content_type="application/pdf"),
        )
    t.refresh_from_db()
    assert t.version == 2 and "avenant" in t.text


def test_rg03_search_respects_rights(records, django_capture_on_commit_callbacks):  # noqa: F811
    with django_capture_on_commit_callbacks(execute=True):
        records.file(
            title="Bail public",
            upload=SimpleUploadedFile("a.pdf", pdf_bytes("parcelle 42 Bonapriso"), content_type="application/pdf"),
        )
        records.file(
            title="Note secrète",
            confidential=True,
            upload=SimpleUploadedFile("b.pdf", pdf_bytes("parcelle 42 litige"), content_type="application/pdf"),
        )
    titles = {r["title"] for r in s.search(records.archivist, "parcelle 42")}
    assert titles == {"Bail public", "Note secrète"}
    assert {r["title"] for r in s.search(records.reader, "parcelle 42")} == {"Bail public"}
    assert s.search(records.outsider, "parcelle") == []
    hit = s.search(records.reader, "bonapriso")[0]
    assert "Bonapriso" in hit["snippet"]


def test_api_and_reindex(records):  # noqa: F811
    records.file(
        title="Sans index",
        upload=SimpleUploadedFile("c.pdf", pdf_bytes("marché de Mboppi"), content_type="application/pdf"),
    )
    DocumentText.objects.all().delete()
    api = client(records.archivist)
    assert api.get(f"/api/v1/archives_fulltext/stats?entity={records.hall.id}").json()["missing"] == 1
    r = api.post("/api/v1/archives_fulltext/reindex", {"entity": records.hall.id}, format="json")
    assert r.status_code == 200 and r.json()["indexed"] == 1
    r = api.get(f"/api/v1/archives_fulltext/search?entity={records.hall.id}&q=Mboppi")
    assert [i["title"] for i in r.json()["items"]] == ["Sans index"]
    assert (
        client(records.reader)
        .post("/api/v1/archives_fulltext/reindex", {"entity": records.hall.id}, format="json")
        .status_code
        == 403
    )
