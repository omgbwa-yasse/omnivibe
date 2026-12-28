"""Public interface of module 121 (document engine).

- `render_text(entity_id=…, code=…, context=…)` → (subject, body) for emails, notifications, letters;
- `render_pdf(entity_id=…, code=… | body=…, context=…, title=…)` → PDF bytes with the entity letterhead;
- `legal_number(...)` → gap-free number from the core sequences (inside the caller's transaction).

Placeholders are `{{ name }}` or `{{ object.field }}`: plain substitution, no logic, no attribute
access beyond dictionaries, so a template written by an administrator cannot run code (SSTI).
"""
from __future__ import annotations

import datetime as dt
import logging
import re
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit, sequences
from omni.core.models import Entity
from omni.core.permissions import ensure_perm

from . import registry
from .models import DocumentTemplate, Letterhead
from .pdf import A4, Page, PdfDocument

ADMIN = "documents.admin"
FIELD = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)\s*\}\}")
MARGIN, BODY_SIZE = 56, 10


# ---- rendering ---------------------------------------------------------------------------------

def _lookup(context: dict, path: str) -> Any:
    value: Any = context
    for part in path.split("."):
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value


def _format(value: Any) -> str:
    if isinstance(value, dt.datetime):
        return timezone.localtime(value).strftime("%d/%m/%Y %H:%M") if timezone.is_aware(value) else \
            value.strftime("%d/%m/%Y %H:%M")
    if isinstance(value, dt.date):
        return value.strftime("%d/%m/%Y")
    return "" if value is None else str(value)


def fill(text: str, context: dict) -> str:
    """A01 — replace every {{ field }}; an unknown field becomes empty."""
    return FIELD.sub(lambda m: _format(_lookup(context, m.group(1))), text)


def fields_used(text: str) -> list[str]:
    return sorted({m.group(1) for m in FIELD.finditer(text)})


def validate_body(text: str) -> None:
    if not text.strip():
        raise ValidationError({"body": [_("The template cannot be empty.")]})
    if "{%" in text or "{#" in text:
        raise ValidationError({"body": [_("Only {{ field }} placeholders are allowed.")]})


def _entity_context(entity: Entity) -> dict:
    head = Letterhead.objects.filter(entity=entity).first()
    return {"entity": {"name": (head.title if head and head.title else entity.name), "code": entity.code},
            "today": timezone.localdate()}


def current(entity_id: int, code: str) -> tuple[str, str, bool]:
    """(subject, body, customised) of a template for the entity: its own version, else the delivered one."""
    spec = registry.spec(code)
    own = DocumentTemplate.objects.filter(entity_id=entity_id, code=code, is_active=True).first()
    if own:
        return own.subject, own.body, True
    return spec.subject, spec.body, False


def render_text(*, entity_id: int, code: str, context: dict) -> tuple[str, str]:
    """A02."""
    entity = Entity.objects.get(pk=entity_id)
    ctx = {**_entity_context(entity), **context}
    subject, body, _custom = current(entity_id, code)
    return fill(subject, ctx), fill(body, ctx)


def draw_letterhead(page: Page, entity: Entity, head: Letterhead | None, *, number: int, total: int) -> float:
    """Header (name, lines) and footer (mandatory mentions, page n/N); returns the y where content starts."""
    width = A4[0] - 2 * MARGIN
    y = A4[1] - MARGIN
    page.text(MARGIN, y, (head.title if head and head.title else entity.name), 13, bold=True)
    y -= 15
    for line in (head.lines.splitlines() if head else [])[:4]:
        page.text(MARGIN, y, line, 8)
        y -= 11
    page.line(MARGIN, y, A4[0] - MARGIN, y)
    if head and head.footer:
        fy = 30 + 9 * min(3, len(head.footer.splitlines()))
        page.line(MARGIN, fy + 8, A4[0] - MARGIN, fy + 8)
        page.paragraph(MARGIN, fy, head.footer, width - 60, 7, 1.3)
    if total > 1:
        page.text(A4[0] - MARGIN - 40, 30, f"{number}/{total}", 7)
    return y - 24


# Renderers added by add-ons: fn(entity_id=, code=, context=, title=) -> PDF bytes, or None to let the built-in
# letter rendering go on. The first that answers wins.
RENDERERS: list = []


def render_pdf(*, entity_id: int, context: dict | None = None, code: str | None = None, body: str | None = None,
               title: str = "") -> bytes:
    """A03 — letter-style PDF: letterhead, title, wrapped body, mandatory mentions on every page."""
    entity = Entity.objects.get(pk=entity_id)
    ctx = {**_entity_context(entity), **(context or {})}
    if code:
        for renderer in RENDERERS:  # an add-on rendering this template its own way (e.g. HTML and CSS)
            try:
                out = renderer(entity_id=entity_id, code=code, context=ctx, title=title)
            except Exception:  # noqa: BLE001 — the built-in rendering stays the fallback
                logging.getLogger(__name__).exception("documents renderer %s", code)
                out = None
            if out:
                return out
        subject, body, _custom = current(entity_id, code)
        title = title or fill(subject, ctx)
    text = fill(body or "", ctx)
    head = Letterhead.objects.filter(entity=entity).first()
    width = A4[0] - 2 * MARGIN
    bottom = 110 if head and head.footer else 60
    from .pdf import wrap
    lines = wrap(text, width, BODY_SIZE)
    step = BODY_SIZE * 1.45
    first_cap = int((A4[1] - 2 * MARGIN - 90 - bottom) / step)
    cap = int((A4[1] - 2 * MARGIN - 60 - bottom) / step)
    chunks = [lines[:first_cap]] + [lines[i:i + cap] for i in range(first_cap, len(lines), cap)]
    pdf = PdfDocument(title=title or entity.name)
    for n, chunk in enumerate(chunks, 1):
        page = pdf.new_page()
        y = draw_letterhead(page, entity, head, number=n, total=len(chunks))
        if n == 1 and title:
            page.text(MARGIN, y, title, 12, bold=True)
            y -= 26
        for line in chunk:
            page.text(MARGIN, y, line, BODY_SIZE)
            y -= step
    return pdf.render()


def legal_number(*, entity_id: int, name: str, pattern: str, on: dt.date | None = None, reset: str = "yearly") -> str:
    """A04 — legal numbering of a document, gap-free (call inside the transaction that saves it)."""
    return sequences.next_number(name=name, pattern=pattern, entity=Entity.objects.get(pk=entity_id),
                                 on=on or timezone.localdate(), reset=reset)


# ---- administration ----------------------------------------------------------------------------

@transaction.atomic
def save_letterhead(*, actor, entity_id: int, title: str, lines: str, footer: str) -> Letterhead:
    """A05."""
    ensure_perm(actor, ADMIN, entity_id=entity_id)
    if len(lines.splitlines()) > 4:
        raise ValidationError({"lines": [_("Four header lines at most.")]})
    if len(footer.splitlines()) > 3:
        raise ValidationError({"footer": [_("Three lines of mentions at most.")]})
    head, _created = Letterhead.objects.get_or_create(entity_id=entity_id)
    head.title, head.lines, head.footer, head.updated_by = title.strip(), lines.strip(), footer.strip(), actor
    head.save()
    audit.log(actor=actor, action="documents.letterhead_saved", obj=head)
    return head


@transaction.atomic
def save_template(*, actor, entity_id: int, code: str, subject: str, body: str) -> DocumentTemplate:
    """A06 — the entity's own version of a delivered template."""
    ensure_perm(actor, ADMIN, entity_id=entity_id)
    spec = registry.spec(code)
    validate_body(body)
    builtin = {"entity", "today"}
    unknown = [f for f in fields_used(subject + body) if f not in spec.fields and f.split(".")[0] not in builtin]
    if unknown:
        raise ValidationError({"body": [_("Unknown fields: %(fields)s") % {"fields": ", ".join(unknown)}]})
    tpl, _created = DocumentTemplate.objects.update_or_create(
        entity_id=entity_id, code=code,
        defaults={"subject": subject.strip(), "body": body, "is_active": True, "updated_by": actor})
    audit.log(actor=actor, action="documents.template_saved", obj=tpl, data={"code": code})
    return tpl


@transaction.atomic
def reset_template(*, actor, entity_id: int, code: str) -> None:
    """A07 — back to the delivered text."""
    ensure_perm(actor, ADMIN, entity_id=entity_id)
    registry.spec(code)
    for tpl in DocumentTemplate.objects.filter(entity_id=entity_id, code=code):
        audit.log(actor=actor, action="documents.template_reset", obj=tpl, data={"code": code})
        tpl.delete()
