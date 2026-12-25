"""Add-on payroll_payslip_email: RG01 closed periods only, RG02 PDF protected by P01, RG03 one successful sending per
payslip (resend on demand), RG04 no address → traced failure."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage

from modules.payroll.models import PayPeriod, Payslip
from modules.payroll.pdf import payslip_pdf
from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

from .models import Sending
from .protect import protect

NAME = "payroll_payslip_email"


def password_for(slip: Payslip) -> str:
    e = slip.employee
    if get_setting(NAME, "password", entity=slip.period.entity_id) == "number":
        return e.number
    return e.birth_date.strftime("%d%m%Y")


def address_for(slip: Payslip) -> str:
    e = slip.employee
    pair = (e.work_email, e.personal_email)
    if get_setting(NAME, "address", entity=slip.period.entity_id) == "personal":
        pair = pair[::-1]
    return next((a for a in pair if a), "")


def hint(slip: Payslip) -> str:
    return (
        "votre matricule"
        if get_setting(NAME, "password", entity=slip.period.entity_id) == "number"
        else "votre date de naissance au format JJMMAAAA"
    )


def send_one(slip: Payslip) -> Sending:
    to = address_for(slip)
    if not to:
        return Sending.objects.create(payslip=slip, ok=False, error="Aucune adresse email")
    try:
        pdf = protect(payslip_pdf(slip), password_for(slip))
        msg = EmailMessage(
            subject=f"Bulletin de paie {slip.period}",
            body=(
                f"Bonjour {slip.employee.first_names},\n\nVotre bulletin de paie {slip.period} est joint. "
                f"Pour l'ouvrir, saisissez {hint(slip)}.\n\n{slip.period.entity.name}"
            ),
            to=[to],
        )
        msg.attach(f"bulletin-{slip.number or slip.pk}.pdf", pdf, "application/pdf")
        msg.send()
    except Exception as exc:  # noqa: BLE001 — the failure is traced, the batch goes on
        return Sending.objects.create(payslip=slip, sent_to=to, ok=False, error=str(exc)[:200])
    return Sending.objects.create(payslip=slip, sent_to=to, ok=True)


def send(period: PayPeriod, *, actor=None, resend: bool = False) -> dict:
    if period.status != PayPeriod.Status.CLOSED:
        raise ValidationError({"period": ["La paie doit être clôturée."]})
    done = set(Sending.objects.filter(payslip__period=period, ok=True).values_list("payslip_id", flat=True))
    sent = failed = 0
    for slip in period.payslips.select_related("employee", "period__entity"):
        if slip.pk in done and not resend:
            continue
        ok = send_one(slip).ok
        sent, failed = sent + ok, failed + (not ok)
    audit.log(
        actor=actor,
        action="payroll_payslip_email.sent",
        obj=period,
        entity_id=period.entity_id,
        data={"sent": sent, "failed": failed},
    )
    return {"sent": sent, "failed": failed}


def on_closed(event: str, payload: dict) -> None:
    eid = payload.get("entity_id")
    if not eid or not is_enabled(NAME, eid) or get_setting(NAME, "auto", entity=eid) in (False, "false", "0", None):
        return
    period = PayPeriod.objects.filter(pk=payload.get("id") or payload.get("period_id")).first()
    if period is not None:
        send(period)


def mask(email: str) -> str:
    if "@" not in email:
        return email
    name, dom = email.split("@", 1)
    return f"{name[:1]}***@{dom}"


def rows(period: PayPeriod) -> list[dict]:
    last = {}
    for s in Sending.objects.filter(payslip__period=period).order_by("sent_at"):
        last[s.payslip_id] = s
    out = []
    for slip in period.payslips.select_related("employee", "period"):
        s = last.get(slip.pk)
        out.append(
            {
                "payslip": str(slip.pk),
                "employee": f"{slip.employee}",
                "address": mask(address_for(slip)),
                "state": "sent" if s and s.ok else "failed" if s else "pending",
                "sent_at": s.sent_at.isoformat() if s else None,
                "error": s.error if s else "",
            }
        )
    return out
