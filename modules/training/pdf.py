"""F19 — certificate and attendance sheet PDFs, drawn with the core PDF writer (module 121)."""
from __future__ import annotations

from modules.documents.pdf import A4, PdfDocument

from .models import Certificate, Session

M = 50


def certificate_pdf(c: Certificate) -> bytes:
    en = c.enrollment
    s, e, course = en.session, en.employee, en.session.course
    doc = PdfDocument(title=f"Attestation {c.number}")
    page = doc.new_page()
    y = A4[1] - M
    page.text(M, y, s.entity.name, 13, bold=True)
    page.text(400, y, f"N° {c.number}", 10)
    y -= 70
    page.text(M, y, "ATTESTATION DE FORMATION", 18, bold=True)
    y -= 45
    for line in (f"Nous attestons que {e.full_name} (matricule {e.number})",
                 f"a suivi la formation « {course.name} »",
                 f"du {s.starts_on:%d/%m/%Y} au {s.ends_on:%d/%m/%Y}, d'une durée de {en.hours} heures,",
                 f"dispensée par {course.provider.name if course.provider_id else s.entity.name}"
                 + (f" ({s.place})" if s.place else "") + ".",
                 f"Résultat : {'réussi' if en.status == 'passed' else en.get_status_display()}."):
        page.text(M, y, line, 11)
        y -= 20
    y -= 30
    page.text(M, y, f"Délivrée le {c.issued_on:%d/%m/%Y}.", 10)
    y -= 60
    page.text(M, y, f"Empreinte SHA-256 : {c.content_hash}", 7)
    return doc.render()


def attendance_sheet_pdf(s: Session) -> bytes:
    doc = PdfDocument(title=f"Émargement {s.number}")
    page = doc.new_page()
    y = A4[1] - M
    page.text(M, y, f"{s.entity.name} — feuille d'émargement", 12, bold=True)
    y -= 18
    page.text(M, y, f"{s.course.name} · session {s.number} · {s.starts_on:%d/%m/%Y} – {s.ends_on:%d/%m/%Y}", 9)
    y -= 14
    page.text(M, y, f"Lieu : {s.place or '—'}   Formateurs : {', '.join(t.label for t in s.trainers.all()) or '—'}", 9)
    y -= 24
    slots = list(s.slots.all())[:10]
    page.text(M, y, "Participant", 8, bold=True)
    for i, sl in enumerate(slots):
        page.text(220 + i * 33, y, f"{sl.date:%d/%m} {sl.part}", 6)
    y -= 6
    page.line(M, y, A4[0] - M, y)
    for en in s.enrollments.filter(status="registered").select_related("employee"):
        y -= 22
        if y < M:
            page = doc.new_page()
            y = A4[1] - M
        page.text(M, y, f"{en.employee.full_name} ({en.employee.number})", 8)
        page.line(M, y - 6, A4[0] - M, y - 6)
    return doc.render()
