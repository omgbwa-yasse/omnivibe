"""Online payment from the site.

RG01 — a payment is asked in module Payments (pending incoming payment, mode P02) by the site's technical
       account, then paid through the mobile-money link of the add-on « Paiement mobile » (/payer/<token>).
RG02 — one open payment per record: asking again for the same order reuses its link.
RG03 — donations and free payments are at least P03.
RG04 — when Payments confirms the payment, the WebPayment is marked paid and `website_payments.paid` is emitted
       (the shop, the restaurant… may react).
"""

from __future__ import annotations

import logging
from decimal import Decimal, InvalidOperation

from django.utils import timezone

from omni.core.settings import get_setting
from omni.events import bus
from omni.sector import RuleError, emit

from .models import WebPayment

A = "website_payments"
SOURCE = "website_payments"
log = logging.getLogger(__name__)


def _p(key, entity_id):
    return get_setting(A, key, entity=entity_id)


def ask(*, site, kind: str, object_ref: str, label: str, amount, payer=None) -> WebPayment:
    from addons.payments_mobile_money import services as mm
    from modules.payments import services as pay
    from modules.website.services import robot

    try:
        amount = Decimal(str(amount))
    except InvalidOperation:
        raise RuleError("RG03", "Montant invalide.", "amount") from None
    if amount <= 0:
        raise RuleError("RG03", "Montant invalide.", "amount")
    if object_ref:
        open_ = WebPayment.objects.filter(
            site=site, kind=kind, object_ref=object_ref, state="pending", payment__status="pending"
        ).first()
        if open_ and open_.amount == amount:
            return open_
    bot = robot(site.entity_id, "payments.add_payment")
    p = pay.request_payment(
        entity_id=site.entity_id,
        amount=amount,
        method_code=_p("method_code", site.entity_id),
        actor=bot,
        source=SOURCE,
        source_ref=f"{kind}:{object_ref}"[:60],
        party_id=payer.pk if payer else None,
        label=label[:200],
    )
    req = mm.link_for_customer(p)
    return WebPayment.objects.create(
        entity_id=site.entity_id,
        site=site,
        kind=kind,
        object_ref=str(object_ref)[:60],
        label=label[:200],
        amount=amount,
        payer=payer,
        payment=p,
        pay_url=f"/payer/{req.token}",
    )


def donation(*, site, amount: str, name: str, phone: str, email: str = "", purpose: str = "") -> WebPayment:
    from modules.website.services import contact_for

    try:
        value = Decimal(str(amount).replace(" ", "").replace(",", "."))
    except InvalidOperation:
        raise RuleError("RG03", "Indiquez un montant.", "amount") from None
    if value < Decimal(str(_p("min_amount", site.entity_id) or 0)):
        raise RuleError("RG03", f"Montant minimal : {_p('min_amount', site.entity_id)}.", "amount")
    payer = contact_for(entity_id=site.entity_id, name=name, email=email, phone=phone)
    return ask(
        site=site, kind="donation", object_ref="", label=f"Don — {purpose or site.name}", amount=value, payer=payer
    )


def on_confirmed(event: str, payload: dict) -> None:
    from modules.payments.models import Payment

    p = Payment.objects.filter(pk=payload.get("id"), source=SOURCE).first()
    if p is None:
        return
    for wp in WebPayment.objects.filter(payment=p, state="pending"):
        wp.state, wp.paid_at = "paid", timezone.now()
        wp.save(update_fields=["state", "paid_at", "updated_at"])
        emit("website_payments.paid", wp, kind=wp.kind, object_ref=wp.object_ref, amount=str(wp.amount))


def order_hook(kind: str, obj, amount, ctx: dict) -> str:
    """« Pay now » after an order of the shop or the restaurant (P01)."""
    site = ctx["site"]
    if not _p("after_order", site.entity_id):
        return ""
    wp = ask(
        site=site,
        kind=kind,
        object_ref=str(obj.pk),
        label=f"Commande {obj.number}",
        amount=amount,
        payer=getattr(obj, "customer", None),
    )
    return f"[Payer maintenant par mobile money]({wp.pay_url})"


def register() -> None:
    from modules.website import blocks as B

    def safe(event, payload):
        try:
            on_confirmed(event, payload)
        except Exception:  # noqa: BLE001
            log.exception("website_payments failed for payment %s", payload.get("id"))

    bus.subscribe("payments.payment.confirmed", safe)
    if order_hook not in B.ORDER_HOOKS:
        B.ORDER_HOOKS.append(order_hook)
