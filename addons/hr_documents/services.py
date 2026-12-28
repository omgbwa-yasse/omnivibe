"""Issue HR certificates from the record (texts in French; the frozen text is the proof).

RG01 — an employment attestation needs a contract in force today.
RG02 — a work certificate is issued only once the employee has left (Code du travail : délivré à la fin du contrat).
RG03 — a salary certificate shows only closed payslips (1 to 12 months); none: refused.
RG04 — an issued certificate is never changed: issue a new one.
"""
from __future__ import annotations

from decimal import Decimal

from django.utils import timezone

from omni.sector import RuleError, assign_number, emit, transition

from .models import Certificate


def _fr_date(d) -> str:
    months = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
              "novembre", "décembre"]
    return f"{d.day} {months[d.month - 1]} {d.year}"


def _fr_month(d) -> str:
    return _fr_date(d).split(" ", 1)[1]


def _money(v: Decimal, currency: str) -> str:
    return f"{int(round(v)):,}".replace(",", " ") + f" {currency}"


def _contracts(employee):
    from modules.hr.models import Contract
    return Contract.objects.filter(employee=employee).exclude(status__in=("draft", "cancelled")).select_related("job", "unit") \
        .order_by("starts_on")


def _name(e) -> str:
    return f"{e.last_name} {e.first_names}".strip()


def compose(cert: Certificate) -> str:
    e, ent = cert.employee, cert.entity
    today = timezone.localdate()
    contracts = list(_contracts(e))
    signer = cert.signatory or "La Direction des ressources humaines"
    head = f"{ent.name}\n\n"
    civ = "Monsieur" if e.sex == "1" else "Madame"
    if cert.kind == Certificate.Kind.EMPLOYMENT:
        c = next((c for c in reversed(contracts) if c.starts_on <= today and (not c.ends_on or c.ends_on >= today)
                  and c.status != "terminated"), None)
        if c is None or e.status not in ("active", "probation", "suspended"):
            raise RuleError("RG01", "No contract in force today: an employment attestation cannot be issued.")
        text = (f"ATTESTATION DE TRAVAIL\n\nNous soussignés, {ent.name}, attestons que {civ} {_name(e)}, "
                f"matricule {e.number}, est employé(e) dans notre entreprise depuis le {_fr_date(contracts[0].starts_on)} "
                f"en qualité de {c.job.name}, au sein du service {c.unit.name}.")
    elif cert.kind == Certificate.Kind.WORK:
        if e.status != "left" or not contracts:
            raise RuleError("RG02", "A work certificate is issued when the employee has left.")
        end = e.left_on or max((c.ends_on for c in contracts if c.ends_on), default=None) or today
        jobs = ", ".join(dict.fromkeys(c.job.name for c in contracts))
        text = (f"CERTIFICAT DE TRAVAIL\n\nNous soussignés, {ent.name}, certifions que {civ} {_name(e)}, "
                f"matricule {e.number}, a été employé(e) dans notre entreprise du {_fr_date(contracts[0].starts_on)} "
                f"au {_fr_date(end)}, en qualité de : {jobs}.\n\n{civ} {_name(e)} nous quitte libre de tout engagement.")
    else:
        from modules.payroll.interface import closed_payslips
        months = max(1, min(12, int(cert.months or 3)))
        slips = list(closed_payslips(e.pk).select_related("period").order_by("-period__starts_on")[:months])
        if not slips:
            raise RuleError("RG03", "No closed payslip: a salary certificate cannot be issued.")
        lines = "\n".join(f"- {_fr_month(s.period.starts_on)} : brut {_money(s.gross, ent.currency)}, "
                          f"net {_money(s.net, ent.currency)}" for s in reversed(slips))
        avg = sum((s.net for s in slips), Decimal(0)) / len(slips)
        text = (f"ATTESTATION DE SALAIRE\n\nNous soussignés, {ent.name}, attestons que {civ} {_name(e)}, "
                f"matricule {e.number}, a perçu les rémunérations suivantes :\n{lines}\n\n"
                f"Salaire net moyen sur la période : {_money(avg, ent.currency)}.")
    purpose = f"\n\nCette attestation est délivrée pour servir et valoir ce que de droit ({cert.purpose})." \
        if cert.purpose else "\n\nCette attestation est délivrée pour servir et valoir ce que de droit."
    return f"{head}{text}{purpose}\n\nFait le {_fr_date(today)}.\n\n{signer}"


def issue(cert: Certificate, *, actor=None, **_):
    if cert.state != Certificate.State.REQUESTED:
        raise RuleError("RG04", "This certificate is already issued or refused: request a new one.")
    cert.body = compose(cert)
    transition(cert, Certificate.State.ISSUED, allowed=(Certificate.State.REQUESTED,), action="issue")
    cert.issued_on = timezone.localdate()
    assign_number(cert, name="hr_documents.certificate", pattern="ATT-{YYYY}-{SEQ:5}")
    cert.save()
    emit("hr_documents.issued", cert, employee_id=cert.employee_id, kind=cert.kind)
    return cert


def refuse(cert: Certificate, *, actor=None, reason: str = "", **_):
    if not reason.strip():
        raise RuleError("RG04", "Say why the request is refused.", "reason")
    transition(cert, Certificate.State.REFUSED, allowed=(Certificate.State.REQUESTED,), action="refuse")
    cert.body = reason.strip()
    cert.save()
    return cert
