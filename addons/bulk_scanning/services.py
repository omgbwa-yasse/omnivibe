"""Scanning batches: the scanner's files are split into documents and filed in the archives (module 14).

No module changes: each document is filed through module 14 (file_document), with its checks, storage,
audit and events — so the full-text index, the OCR (ai_ocr) and the seals (evidential_archiving) follow by
themselves when installed.

RG01 — separation by a separator sheet (QR code « OMNI-SEP », printed from the batch), by a blank page, or one
document per file. Separator and blank pages are not kept.
RG02 — a separator sheet may carry the title of the next document (« OMNI-SEP|titre=… »).
RG03 — PDFs and images (PNG, JPEG, TIFF) are accepted; images are turned into PDF pages.
RG04 — a document that cannot be filed is reported in the batch, the others are filed.
RG05 — a processed batch is closed: files cannot be added any more.
"""
from __future__ import annotations

import io
import logging

from django.core.files.uploadedfile import SimpleUploadedFile
from django.http import HttpResponse, JsonResponse

from omni.api import _auth
from omni.core.permissions import has_perm
from omni.sector import RuleError

from .models import Batch, BatchDocument

log = logging.getLogger(__name__)
SEP = "OMNI-SEP"
IMAGES = {"image/png", "image/jpeg", "image/tiff"}


def separator_sheet(title: str = "") -> bytes:
    """A4 page with the separator QR code (and the next title in clear)."""
    import segno
    from PIL import Image, ImageDraw
    page = Image.new("RGB", (1240, 1754), "white")
    data = SEP + (f"|titre={title}" if title else "")
    qr = segno.make(data, error="h")
    buf = io.BytesIO()
    qr.save(buf, kind="png", scale=18, border=2)
    img = Image.open(io.BytesIO(buf.getvalue())).convert("RGB")
    page.paste(img, ((1240 - img.width) // 2, 420))
    draw = ImageDraw.Draw(page)
    draw.text((120, 200), "FEUILLE DE SÉPARATION — ne pas archiver", fill="black")
    if title:
        draw.text((120, 260), f"Document suivant : {title}", fill="black")
    out = io.BytesIO()
    page.save(out, format="PDF", resolution=150)
    return out.getvalue()


def _pages(data: bytes, mime: str):
    """[(PdfPage-or-image bytes, PIL image)] in order."""
    import pypdfium2 as pdfium
    from PIL import Image
    if mime == "application/pdf":
        doc = pdfium.PdfDocument(data)
        return [("pdf", i, doc[i].render(scale=1).to_pil()) for i in range(len(doc))]
    if mime in IMAGES:
        img = Image.open(io.BytesIO(data))
        frames = []
        for n in range(getattr(img, "n_frames", 1)):
            img.seek(n)
            frames.append(("img", n, img.convert("RGB").copy()))
        return frames
    raise RuleError("RG03", f"Type de fichier non accepté : {mime or 'inconnu'}.", field="file")


def _separator(image) -> tuple[bool, str]:
    import zxingcpp
    for r in zxingcpp.read_barcodes(image):
        if r.text.startswith(SEP):
            title = ""
            for part in r.text.split("|")[1:]:
                if part.startswith("titre="):
                    title = part[6:]
            return True, title
    return False, ""


def _blank(image) -> bool:
    """Almost no ink: fewer than 0.3 % dark pixels (scanner dust and edges tolerated)."""
    gray = image.convert("L")
    gray.thumbnail((600, 850))
    hist = gray.histogram()
    return sum(hist[:160]) / max(1, gray.width * gray.height) < 0.003


def _to_pdf(data: bytes, mime: str, pages: list) -> bytes:
    from pypdf import PdfReader, PdfWriter
    out = io.BytesIO()
    if mime == "application/pdf":
        reader, writer = PdfReader(io.BytesIO(data)), PdfWriter()
        for _kind, index, _img in pages:
            writer.add_page(reader.pages[index])
        writer.write(out)
    else:
        images = [img for _k, _i, img in pages]
        images[0].save(out, format="PDF", save_all=True, append_images=images[1:], resolution=200)
    return out.getvalue()


def split(batch: Batch, data: bytes, mime: str) -> list[tuple[str, list]]:
    pages = _pages(data, mime)
    batch.pages += len(pages)
    if batch.separator == Batch.Separator.FILE:
        return [("", pages)]
    groups, current, title = [], [], ""
    for page in pages:
        if batch.separator == Batch.Separator.QR:
            is_sep, next_title = _separator(page[2])
        else:
            is_sep, next_title = _blank(page[2]), ""
        if is_sep:
            if current:
                groups.append((title, current))
            current, title = [], next_title
            continue
        current.append(page)
    if current:
        groups.append((title, current))
    return groups


def add_file(batch: Batch, *, actor, name: str, data: bytes, mime: str) -> list[BatchDocument]:
    from modules.archives.services.archive import file_document
    if batch.state != Batch.State.OPEN:
        raise RuleError("RG05", "Ce lot est clos.", field="file")
    made = []
    for title, pages in split(batch, data, mime):
        n = batch.documents + 1
        label = title or f"{batch.title_prefix or batch.name} — {n:03d}"
        upload = SimpleUploadedFile(f"{label[:80]}.pdf", _to_pdf(data, mime, pages), content_type="application/pdf")
        try:
            doc = file_document(actor=actor, entity_id=batch.entity_id, node_id=batch.node_id, title=label[:255],
                                upload=upload, confidential=batch.confidential,
                                source=("bulk_scanning", str(batch.pk), batch.name[:100]))
        except Exception as e:  # noqa: BLE001 — RG04
            batch.errors = [*batch.errors, {"file": name, "document": label, "error": str(e)[:300]}][-200:]
            continue
        batch.documents = n
        made.append(BatchDocument.objects.create(batch=batch, document_id=doc.pk, title=label[:255],
                                                 pages=len(pages), source=name[:255]))
    batch.save(update_fields=["pages", "documents", "errors"])
    return made


def close(obj: Batch, *, actor=None, **body) -> dict:
    from omni.sector import transition
    transition(obj, "done", allowed={"open"}, action="close")
    obj.save(update_fields=["state"])
    return {"documents": obj.documents}


def files_view(request, pk: int):
    """POST bulk_scanning/batches/<pk>/files (multipart `files`) → documents filed."""
    import mimetypes
    if denied := _auth(request):
        return denied
    batch = Batch.objects.filter(pk=pk).first()
    if batch is None or not has_perm(request.user, "bulk_scanning.operate", entity_id=batch.entity_id):
        return JsonResponse({"message": "Not found"}, status=404)
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    made = []
    try:
        for f in request.FILES.getlist("files") or request.FILES.getlist("file"):
            mime = f.content_type or mimetypes.guess_type(f.name)[0] or ""
            made += add_file(batch, actor=request.user, name=f.name, data=f.read(), mime=mime)
    except RuleError as e:
        return JsonResponse({"errors": e.message_dict}, status=422)
    return JsonResponse({"filed": [{"document": str(d.document_id), "title": d.title, "pages": d.pages} for d in made],
                         "pages": batch.pages, "documents": batch.documents, "errors": batch.errors}, status=201)


def separator_view(request):
    if denied := _auth(request):
        return denied
    resp = HttpResponse(separator_sheet(request.GET.get("titre", "")[:120]), content_type="application/pdf")
    resp["Content-Disposition"] = 'inline; filename="separateur.pdf"'
    return resp
