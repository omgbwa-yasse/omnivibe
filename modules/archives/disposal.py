"""A08 — Disposal list (bordereau d'élimination) of the documents whose destruction is due.

The archivist prints it, has it signed (producing service, archivist, and the authority that
must approve destructions where the law requires it), then destroys each document quoting the
list's reference. The list is reproducible: same reference and content for the same day.
"""
from __future__ import annotations

from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import gettext as _

from modules.documents.models import Letterhead
from modules.documents.pdf import PdfDocument
from modules.documents.services import draw_letterhead
from omni.core.models import Entity

from .models import Document, FilingNode


def disposal_reference(entity: Entity, day=None) -> str:
    day = day or timezone.localdate()
    return f"BE-{entity.pk}-{day:%Y%m%d}"


def due_for_destruction(entity_id: int):
    return (Document.objects.filter(entity_id=entity_id, status=Document.Status.CLOSED,
                                    disposal_due_on__lte=timezone.localdate(),
                                    retention_rule__final_action__in=[FilingNode.FinalAction.DESTROY,
                                                                      FilingNode.FinalAction.REVIEW])
            .select_related("node", "retention_rule").prefetch_related("versions").order_by("node__code", "document_date", "title"))


def render_disposal_list(entity: Entity, documents) -> tuple[str, bytes]:
    reference = disposal_reference(entity)
    pdf = PdfDocument(title=f"{_('Disposal list')} {reference}")
    rows = list(documents)
    head = Letterhead.objects.filter(entity=entity).first()
    per_page = 20
    pages = [rows[i:i + per_page] for i in range(0, len(rows), per_page)] or [[]]
    for n, chunk in enumerate(pages, 1):
        p = pdf.new_page()
        top_y = draw_letterhead(p, entity, head, number=n, total=len(pages))
        p.text(50, top_y, _("Disposal list"), 16, bold=True)
        p.text(50, top_y - 18, f"{_('Reference')} {reference}", 10)
        p.text(50, top_y - 32, f"{_('Date')} : {date_format(timezone.localdate(), 'DATE_FORMAT')}"
                        f" — {_('Page')} {n}/{len(pages)} — {_('%(count)s document(s)') % {'count': len(rows)}}", 9)
        y = top_y - 60
        columns = ((50, _("Classification code")), (95, _("Title")), (330, _("Date")), (390, _("Due on")),
                   (450, _("Checksum")))
        for x, label in columns:
            p.text(x, y, label, 9, bold=True)
        p.line(50, y - 4, 545, y - 4)
        y -= 18
        for doc in chunk:
            version = next(iter(doc.versions.all()), None)
            p.text(50, y, doc.node.code[:8], 8)
            p.text(95, y, (doc.title[:46] + "…") if len(doc.title) > 47 else doc.title, 8)
            p.text(330, y, doc.document_date.strftime("%d/%m/%Y") if doc.document_date else "—", 8)
            p.text(390, y, doc.disposal_due_on.strftime("%d/%m/%Y") if doc.disposal_due_on else "—", 8)
            p.text(450, y, (version.sha256[:16] + "…") if version else "—", 7)
            y -= 16
        if not chunk:
            p.text(50, y, _("No document is due for destruction."), 9)
        if n == len(pages):
            top = 170
            p.text(50, top + 20, _("The documents listed above may be destroyed. Signatures:"), 9)
            for i, who in enumerate((_("Producing service"), _("Archivist"), _("Approving authority"))):
                x = 50 + i * 170
                p.rect(x, 80, 160, top - 80)
                p.text(x + 6, top - 14, who, 9, bold=True)
                p.text(x + 6, 90, _("Date and signature"), 7)
    return reference, pdf.render()
