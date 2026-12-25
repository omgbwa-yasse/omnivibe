"""Add-on microfinance_mobile_money — RG01 the amount asked is what has fallen due (instalments and penalties), else
the next instalment; RG02 one open request per loan: a new request replaces a pending one whose amount changed;
RG03 the operator's confirmation books the repayment (channel « mobile ») once, a refusal of Microfinance (loan closed,
amount above what may be paid) leaves the request « to settle » with the reason; RG04 the link can leave by SMS."""
from __future__ import annotations

import datetime as dt
import logging
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from modules.microfinance import services as mf
from modules.microfinance.models import Loan
from omni.core.activation import is_enabled
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

from .models import RepaymentRequest as R

NAME = "microfinance_mobile_money"
SOURCE = "microfinance_mm"
logger = logging.getLogger("omni.microfinance_mobile_money")


def _robot(entity_id: int):
    from omni.core.models import Grant

    user, created = get_user_model().objects.get_or_create(username="robot-microfinance-mm", defaults={
        "first_name": "Remboursements", "last_name": "mobile money"})
    if created:
        user.set_unusable_password()
        user.save()
    for perm in ("payments.add_payment", "payments.cancel_payment"):
        Grant.objects.get_or_create(user=user, entity_id=entity_id, permission=perm)
    return user


def next_due(loan: Loan, on: dt.date | None = None) -> tuple[Decimal, dt.date | None]:
    """RG01 — fallen due (with penalties), else the next unpaid instalment."""
    on = on or timezone.localdate()
    due = mf.amount_due(loan, on)
    if due > 0:
        first = loan.schedule.filter(due_date__lte=on, paid_on__isnull=True).order_by("n").first()
        return due, first.due_date if first else on
    inst = loan.schedule.filter(paid_on__isnull=True).order_by("n").first()
    return (inst.due, inst.due_date) if inst and inst.due > 0 else (Decimal(0), None)


def _sms(req: R) -> str:
    if not (get_setting(NAME, "send_sms", entity=req.entity_id) and is_enabled("notifications_sms_whatsapp",
                                                                                req.entity_id)):
        return ""
    phone = req.loan.member.contact.phone or ""
    if not phone:
        return "no_phone"
    from addons.notifications_sms_whatsapp import services as sms

    when = f" avant le {req.due_date:%d/%m/%Y}" if req.due_date else ""
    msg = sms.send(entity_id=req.entity_id, phone=phone, source="microfinance",
                   body=f"Prêt {req.loan.number} : échéance de {req.amount:,.0f} XAF{when}. "
                        f"Payer par mobile money : {req.link}".replace(",", " "))
    return msg.status


@transaction.atomic
def request_link(loan: Loan, *, actor=None, on: dt.date | None = None) -> R:
    """RG01 / RG02 / RG04 — the link for what the member owes now."""
    from addons.payments_mobile_money import services as mm
    from modules.payments import services as pay
    from modules.payments.workflows import payment_flow

    if actor is not None:
        ensure_perm(actor, "microfinance.repay_loan", entity_id=loan.entity_id)
    loan = Loan.objects.select_related("member__contact").get(pk=loan.pk)
    if loan.status != "disbursed":
        raise ValidationError({"loan": ["Seul un prêt décaissé se rembourse."]})
    amount, due_date = next_due(loan, on)
    if amount <= 0:
        raise ValidationError({"loan": ["Rien à rembourser pour ce prêt."]})
    robot = _robot(loan.entity_id)
    open_ = R.objects.select_for_update().filter(loan=loan, state=R.State.REQUESTED).first()
    if open_ and open_.amount == amount and open_.payment.status == "pending":
        return open_
    if open_:
        if open_.payment.status == "pending":
            payment_flow.run(open_.payment, "cancel", actor=robot, data={"reason": "Montant dû modifié"})
        open_.state = R.State.CANCELLED
        open_.save(update_fields=["state", "updated_at"])
    p = pay.request_payment(entity_id=loan.entity_id, amount=amount, method_code="mobile_money", actor=robot,
                            source=SOURCE, source_ref=str(loan.pk), party_id=loan.member.contact_id,
                            label=f"Échéance prêt {loan.number}"[:200])
    req = R.objects.create(entity_id=loan.entity_id, loan=loan, payment=p, amount=amount, due_date=due_date)
    req.link = mm.web_url(mm.link_for_customer(p))
    req.sms_state = _sms(req)
    req.save(update_fields=["link", "sms_state"])
    return req


def settle(req: R) -> R:
    """RG03 — book the repayment once."""
    with transaction.atomic():
        req = R.objects.select_for_update().select_related("loan", "payment").get(pk=req.pk)
        if req.state == R.State.REPAID:
            return req
        p = req.payment
        if p.status != "confirmed":
            return req
        try:
            with transaction.atomic():
                r = mf.repay(req.loan, None, {"amount": str(p.amount), "channel": "mobile",
                                              "date": (p.date or timezone.localdate()).isoformat()})
        except Exception as e:  # noqa: BLE001 — the money arrived: keep it visible for a manual settlement
            req.state, req.error = R.State.FAILED, str(getattr(e, "message", e))[:255]
            req.save(update_fields=["state", "error", "updated_at"])
            logger.warning("microfinance mobile money %s not booked: %s", req.pk, req.error)
            return req
        req.state, req.repayment, req.error = R.State.REPAID, r, ""
        req.save(update_fields=["state", "repayment", "error", "updated_at"])
    return req


def on_payment_confirmed(event: str, payload: dict) -> None:
    req = R.objects.filter(payment_id=payload.get("id")).first()
    if req is not None and is_enabled(NAME, req.entity_id):
        settle(req)


def daily_links(on: dt.date | None = None) -> int:
    """P02 — each morning, a link for the instalments due within P01 days that have none open."""
    on = on or timezone.localdate()
    made = 0
    for loan in Loan.objects.filter(status="disbursed").exclude(
            pk__in=R.objects.filter(state=R.State.REQUESTED).values("loan_id")):
        eid = loan.entity_id
        if not (is_enabled(NAME, eid) and get_setting(NAME, "auto_links", entity=eid)):
            continue
        horizon = on + dt.timedelta(days=int(get_setting(NAME, "days_before", entity=eid)))
        if loan.schedule.filter(paid_on__isnull=True, due_date__lte=horizon).exists():
            try:
                request_link(loan, on=on)
                made += 1
            except ValidationError as e:
                logger.info("no link for loan %s: %s", loan.pk, e)
    return made
