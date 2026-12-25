"""F16 — payslip PDF (mandatory mentions of the labour code, docs/01b L1), drawn with the core PDF writer (121)."""
from __future__ import annotations

from decimal import Decimal

from modules.documents.pdf import A4, PdfDocument

from .models import EmployerRegistration, Payslip

M = 40


def money(v) -> str:
    if v in (None, ""):
        return ""
    d = Decimal(v).quantize(Decimal("1"))
    return f"{d:,}".replace(",", " ")


def payslip_pdf(slip: Payslip) -> bytes:
    e, period, entity = slip.employee, slip.period, slip.period.entity
    reg = EmployerRegistration.objects.filter(entity_id=entity.pk).first()
    doc = PdfDocument(title=f"Bulletin {slip.number or period}")
    page = doc.new_page()
    y = A4[1] - M
    page.text(M, y, entity.name, 13, bold=True)
    page.text(360, y, "BULLETIN DE PAIE", 13, bold=True)
    y -= 15
    page.text(M, y, f"N° CNPS employeur : {reg.social_number if reg else ''}   NIU : {reg.tax_id if reg else ''}", 8)
    page.text(360, y, f"Période : {period.starts_on:%d/%m/%Y} au {period.ends_on:%d/%m/%Y}", 9)
    y -= 12
    page.text(360, y, f"N° : {slip.number or '(provisoire)'}   Paiement : {period.payment_date:%d/%m/%Y}", 9)
    y -= 20
    sit = slip.situation or {}
    for label, value in (("Salarié", f"{e.full_name} — matricule {e.number}"),
                         ("N° CNPS", e.social_security_number or "—"),
                         ("Catégorie / échelon", f"{sit.get('category', '') or '—'} / {sit.get('step', '') or '—'}"),
                         ("Date d'entrée", f"{e.hired_on:%d/%m/%Y}" if e.hired_on else "—"),
                         ("Horaire hebdomadaire", f"{sit.get('weekly_hours', '')} h"),
                         ("Jours payés", str(slip.paid_days))):
        page.text(M, y, f"{label} : {value}", 9)
        y -= 12
    y -= 8
    cols = [(M, "Rubrique"), (250, "Base"), (310, "Taux"), (360, "Gain"), (420, "Retenue"), (480, "Patronal")]
    page.line(M, y + 10, A4[0] - M, y + 10)
    for x, t in cols:
        page.text(x, y, t, 8, bold=True)
    y -= 6
    page.line(M, y, A4[0] - M, y)
    y -= 12
    for ln in slip.lines.filter(printable=True).order_by("order", "code", "pk"):
        if y < 120:
            page = doc.new_page()
            y = A4[1] - M
        earning = ln.kind == "earning"
        page.text(M, y, ln.label[:48], 8)
        page.text(250, y, money(ln.base), 8)
        page.text(310, y, f"{ln.rate.normalize()}" if ln.rate is not None else "", 8)
        page.text(360, y, money(ln.amount) if earning else "", 8)
        page.text(420, y, money(ln.amount) if not earning and ln.amount else "", 8)
        page.text(480, y, money(ln.employer_amount) if ln.employer_amount else "", 8)
        y -= 11
    y -= 4
    page.line(M, y + 8, A4[0] - M, y + 8)
    for label, value in (("Salaire brut", slip.gross), ("Total des retenues", slip.deductions),
                         ("NET À PAYER", slip.net), ("Charges patronales", slip.employer_charges),
                         ("Coût employeur", slip.employer_cost)):
        page.text(300, y, label, 9, bold=label == "NET À PAYER")
        page.text(480, y, f"{money(value)} {entity.currency}", 9, bold=label == "NET À PAYER")
        y -= 12
    y -= 10
    page.paragraph(M, y, "Bulletin à conserver sans limitation de durée. Aucune mention de l'exercice du droit de "
                   "grève ou d'activité syndicale ne figure sur ce bulletin.", A4[0] - 2 * M, 7)
    if slip.content_hash:
        page.text(M, 40, f"Empreinte SHA-256 : {slip.content_hash}", 6)
    return doc.render()
