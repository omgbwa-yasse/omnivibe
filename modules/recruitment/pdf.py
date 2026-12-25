"""F14 — offer letter PDF, drawn with the core PDF writer (module 121)."""
from __future__ import annotations

from modules.documents.pdf import A4, PdfDocument

from .models import JobOffer

M = 50


def offer_letter_pdf(o: JobOffer) -> bytes:
    a = o.application
    c, op = a.candidate, a.opening
    doc = PdfDocument(title=f"Proposition {op.number}")
    page = doc.new_page()
    y = A4[1] - M
    page.text(M, y, o.entity.name, 13, bold=True)
    page.text(400, y, f"Offre {op.number}", 10)
    y -= 60
    page.text(M, y, f"À l'attention de {c.first_names} {c.last_name}".strip(), 11)
    y -= 40
    page.text(M, y, "PROPOSITION D'EMBAUCHE", 16, bold=True)
    y -= 35
    lines = [f"Nous avons le plaisir de vous proposer le poste « {op.title} »,",
             f"au sein de l'unité {op.unit.name}, à compter du {o.start_on:%d/%m/%Y}.",
             f"Rémunération mensuelle brute : {o.salary:,.0f} {o.currency}.".replace(",", " ")]
    if o.contract_type_code:
        lines.append(f"Type de contrat : {o.contract_type_code}"
                     + (f", jusqu'au {o.ends_on:%d/%m/%Y}" if o.ends_on else "") + ".")
    if o.probation_months:
        lines.append(f"Période d'essai : {o.probation_months} mois.")
    for b in (o.benefits or "").splitlines():
        if b.strip():
            lines.append(f"• {b.strip()}")
    lines.append(f"Merci de nous faire connaître votre réponse avant le {o.respond_by:%d/%m/%Y}.")
    for line in lines:
        page.text(M, y, line, 11)
        y -= 20
    y -= 40
    page.text(M, y, "Pour l'entreprise,", 11)
    page.text(330, y, "Bon pour accord, le candidat :", 11)
    return doc.render()
