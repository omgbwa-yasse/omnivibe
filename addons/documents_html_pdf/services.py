"""HTML and CSS templates rendered as faithful PDFs (tables, fonts, colours, page breaks, repeated header/footer).

No module changes: module 121 lets an add-on render a template code its own way (documents.services.RENDERERS).
When an active HTML template has the code of a module's template (invoice, letter…), every PDF that module asks
for comes from it; the built-in letter rendering stays the fallback if the browser engine is missing or fails.

RG01 — merge fields are those of module 121 ({{ field }}), escaped: data never becomes HTML.
RG02 — no script runs and nothing is fetched from the network: scripts are removed and a content security
policy blocks the rest (only data: images, fonts and inline CSS).
RG03 — one active template per code and entity.
RG04 — the engine is the Chrome or Edge browser of the server, headless (P01 its path, P02 the time limit).
"""
from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import tempfile

from omni.core.settings import get_setting
from omni.sector import RuleError

from .models import HtmlTemplate

SCRIPT = re.compile(r"<\s*script\b.*?<\s*/\s*script\s*>|<\s*script\b[^>]*/?>|\son\w+\s*=\s*(\"[^\"]*\"|'[^']*'|\S+)",
                    re.I | re.S)
REMOTE = re.compile(r"""(src|href)\s*=\s*["']\s*(https?:|//|file:)""", re.I)
# No script, no network: only inline styles and data: images or fonts.
CSP = ('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; '
       'font-src data:; style-src \'unsafe-inline\'">')
CANDIDATES = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
              "/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/google-chrome"]


def browser() -> str | None:
    configured = str(get_setting("documents_html_pdf", "browser_path") or "")
    for c in [configured, shutil.which("chromium") or "", shutil.which("google-chrome") or "", *CANDIDATES]:
        if c and os.path.exists(c):
            return c
    return None


def _escaped(value):
    if isinstance(value, dict):
        return {k: _escaped(v) for k, v in value.items()}
    if isinstance(value, str):
        return html.escape(value)
    return value


def clean(markup: str) -> str:
    return REMOTE.sub(r'\1="#', SCRIPT.sub("", markup or ""))


def document(t: HtmlTemplate, context: dict) -> str:
    from modules.documents.services import fill
    ctx = _escaped(context)
    size = f"{t.page_size} {t.orientation}"
    band = 14 if (t.header_html or t.footer_html) else 0
    css = (f"@page {{ size: {size}; margin: {t.margin_mm + band}mm {t.margin_mm}mm; }}"
           "body { font-family: Arial, Helvetica, sans-serif; font-size: 11pt; margin: 0; }"
           ".omni-head, .omni-foot { position: fixed; left: 0; right: 0; }"
           f".omni-head {{ top: -{band}mm; }} .omni-foot {{ bottom: -{band}mm; }}"
           "table { border-collapse: collapse; } tr, img { break-inside: avoid; }"
           ".page-break { break-after: page; }" + (t.css or ""))
    head = f'<div class="omni-head">{fill(clean(t.header_html), ctx)}</div>' if t.header_html else ""
    foot = f'<div class="omni-foot">{fill(clean(t.footer_html), ctx)}</div>' if t.footer_html else ""
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8">{CSP}<style>{clean(css)}</style></head>'
            f"<body>{head}{foot}{fill(clean(t.html), ctx)}</body></html>")


def to_pdf(markup: str, entity_id: int | None = None) -> bytes:
    exe = browser()
    if not exe:
        raise RuleError("RG04", "Aucun navigateur Chrome ou Edge trouvé sur le serveur pour le rendu PDF.")
    timeout = int(get_setting("documents_html_pdf", "timeout_seconds", entity=entity_id) or 60)
    with tempfile.TemporaryDirectory() as tmp:
        src, out = os.path.join(tmp, "doc.html"), os.path.join(tmp, "doc.pdf")
        with open(src, "w", encoding="utf-8") as f:
            f.write(markup)
        cmd = [exe, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-first-run", "--disable-extensions",
               "--no-pdf-header-footer",
               f"--user-data-dir={os.path.join(tmp, 'profile')}", f"--print-to-pdf={out}",
               "file:///" + src.replace("\\", "/")]
        try:
            subprocess.run(cmd, capture_output=True, timeout=timeout, check=False)
        except subprocess.TimeoutExpired:
            raise RuleError("RG04", "Le rendu PDF a dépassé le temps permis.") from None
        if not os.path.exists(out):
            raise RuleError("RG04", "Le navigateur n'a pas produit de PDF.")
        with open(out, "rb") as f:
            return f.read()


def render(t: HtmlTemplate, context: dict | None = None) -> bytes:
    from modules.documents.services import _entity_context
    from omni.core.models import Entity
    ctx = {**_entity_context(Entity.objects.get(pk=t.entity_id)), **(context or {})}
    return to_pdf(document(t, ctx), t.entity_id)


def renderer(*, entity_id: int, code: str, context: dict, title: str = "") -> bytes | None:
    """Hook of module 121: the active HTML template of this code, if any (None: the built-in rendering)."""
    t = HtmlTemplate.objects.filter(entity_id=entity_id, code=code, is_active=True).first()
    if t is None or not browser():
        return None
    return to_pdf(document(t, context), entity_id)


def validate(t: HtmlTemplate) -> None:
    if t.is_active and t.code and HtmlTemplate.objects.filter(entity_id=t.entity_id, code=t.code, is_active=True) \
            .exclude(pk=t.pk).exists():
        raise RuleError("RG03", "Un autre modèle HTML actif porte déjà ce code.", field="code")


def preview(obj: HtmlTemplate, *, actor=None, **body) -> dict:
    import base64
    pdf = render(obj, body.get("sample") or {})
    return {"pdf_base64": base64.b64encode(pdf).decode(), "size": len(pdf)}


def pdf_view(request, pk: int):
    """GET documents_html_pdf/templates/<pk>/pdf → the PDF with the sample data of the entity."""
    from django.http import HttpResponse, JsonResponse

    from omni.api import _auth
    from omni.core.permissions import has_perm
    if denied := _auth(request):
        return denied
    t = HtmlTemplate.objects.filter(pk=pk).first()
    if t is None or not has_perm(request.user, "documents_html_pdf.view", entity_id=t.entity_id):
        return JsonResponse({"message": "Not found"}, status=404)
    try:
        pdf = render(t)
    except RuleError as e:
        return JsonResponse({"message": str(e)}, status=422)
    resp = HttpResponse(pdf, content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="{t.name[:60]}.pdf"'
    return resp


def register() -> None:
    from django.db.models.signals import pre_save

    from modules.documents.services import RENDERERS
    if renderer not in RENDERERS:
        RENDERERS.append(renderer)
    pre_save.connect(lambda sender, instance, **kw: validate(instance), sender=HtmlTemplate,
                     dispatch_uid="documents_html_pdf_validate", weak=False)
