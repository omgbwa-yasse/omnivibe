"""The gateway reads the files any module returns (no code in the module)."""
import io

from django.http import FileResponse, HttpResponse

from modules.ai_gateway.catalog import normalize


def test_text_and_streamed_files_are_read():
    r = HttpResponse("Comptable, SYSCOHADA, Sage 100".encode(), content_type="text/plain; charset=utf-8")
    r["Content-Disposition"] = 'attachment; filename="cv.txt"'
    out = normalize(r)
    assert out["file"] == "cv.txt" and "SYSCOHADA" in out["text"] and not out["truncated"]
    f = FileResponse(io.BytesIO(b"<p>Ing\xc3\xa9nieur r\xc3\xa9seaux</p>"), content_type="text/html")
    assert "Ingénieur réseaux" in normalize(f)["text"]


def test_image_is_reported_not_read():
    out = normalize(HttpResponse(b"\x89PNG....", content_type="image/png"))
    assert "OCR" in out["message"] and out["size"] == 8
