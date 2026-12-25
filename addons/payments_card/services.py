"""Open a card checkout for a payment link, read its answer, confirm the payment."""
from __future__ import annotations

import logging
import os

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from addons.connectors import services as conn
from addons.connectors.services import ProviderError
from addons.payments_mobile_money import services as mm
from addons.payments_mobile_money.models import MobileMoneyRequest
from modules.payments import services as pay
from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

from .models import CardCheckout
from .providers import PROVIDERS

NAME = "payments_card"
MAX_ATTEMPTS = 5
logger = logging.getLogger("omni.payments_card")
CONNECTOR = conn.Connector(name=NAME, label="Paiement par carte", perm="payments.view_payment", providers=PROVIDERS,
                           href="/payments")


def conf(key: str, entity_id: int):
    return get_setting(NAME, key, entity=entity_id)


def available(req: MobileMoneyRequest) -> bool:
    return is_enabled(NAME, req.entity_id) and bool(conf("enabled", req.entity_id))


def open_checkout(req: MobileMoneyRequest) -> CardCheckout:
    if not available(req):
        raise ValidationError({"card": ["Le paiement par carte n'est pas proposé pour ce lien."]})
    if req.status not in ("waiting", "failed") or req.payment.status != "pending":
        raise ValidationError({"card": ["Ce paiement n'attend plus de règlement."]})
    live = req.card_checkouts.filter(status="pending").first()
    if live and live.provider != "demo" and live.redirect_url:
        return live
    if req.card_checkouts.count() >= MAX_ATTEMPTS:
        raise ValidationError({"card": ["Trop de tentatives : demandez un nouveau lien."]})
    p = CONNECTOR.provider(req.entity_id)
    if p.missing():
        raise ValidationError({"card": ["Le paiement par carte n'est pas encore configuré."]})
    api = os.environ.get("OMNI_PUBLIC_API_URL", "http://127.0.0.1:8000/api/v1").rstrip("/")
    try:
        with conn.call(NAME, req.entity_id, "ouvrir un paiement", provider=p.code) as note:
            ref, url = p.open(req, return_url=mm.web_url(req), notify_url=f"{api}/payments_card/callback/{p.code}")
            note["detail"] = f"{req.payment.number or req.payment.pk} : {ref}"
    except ProviderError as e:
        raise ValidationError({"card": [str(e)]}) from None
    except Exception:
        raise ValidationError({"card": ["Le prestataire de paiement n'a pas pu être joint."]}) from None
    req.card_checkouts.filter(status="pending").update(status="expired")
    return CardCheckout.objects.create(request=req, entity_id=req.entity_id, provider=p.code, ref=ref,
                                       redirect_url=url)


def refresh(co: CardCheckout) -> CardCheckout:
    if co.status != "pending":
        return co
    try:
        with conn.call(NAME, co.entity_id, "lire le paiement", provider=co.provider, direction="in") as note:
            status, message = PROVIDERS[co.provider].state(co)
            note["detail"] = f"{co.ref} : {status}"
    except Exception:
        return co
    if status == "pending":
        return co
    with transaction.atomic():
        co = CardCheckout.objects.select_for_update().select_related("request__payment").get(pk=co.pk)
        if co.status != "pending":
            return co
        req = co.request
        if status == "paid":
            if req.payment.status == "pending":
                pay.confirm_payment(payment=req.payment, actor=mm.robot(co.entity_id), reference=f"carte:{co.ref}"[:100])  # noqa: E501
            req.status, req.message, req.provider_ref = "successful", "", f"carte:{co.ref}"[:100]
            req.save(update_fields=["status", "message", "provider_ref", "updated_at"])
            audit.log(actor=None, action="payments.card_paid", obj=req.payment, entity_id=co.entity_id,
                      data={"provider": co.provider, "ref": co.ref})
        co.status, co.message = status, message[:300]
        co.save(update_fields=["status", "message", "updated_at"])
    return co


def demo_answer(req: MobileMoneyRequest, ok: bool) -> CardCheckout:
    co = req.card_checkouts.filter(status="pending", provider="demo").first()
    if co is None:
        raise ValidationError({"card": ["Aucun paiement par carte de démonstration en cours."]})
    co.demo_answer = "ok" if ok else "ko"
    co.save(update_fields=["demo_answer"])
    return refresh(co)


def refresh_pending() -> int:
    n = 0
    for co in CardCheckout.objects.filter(status="pending").select_related("request")[:200]:
        if co.request.expires_at <= timezone.now():
            co.status = "expired"
            co.save(update_fields=["status", "updated_at"])
            continue
        if refresh(co).status != "pending":
            n += 1
    return n


def on_callback(provider: str, hint: str) -> None:
    """A notification says « look again »: its content is never trusted."""
    qs = CardCheckout.objects.filter(provider=provider, status="pending")
    if hint:
        qs = qs.filter(ref=hint[:120])
    for co in qs[:20]:
        refresh(co)


def public(req: MobileMoneyRequest) -> dict:
    """payments_mobile_money.PUBLIC_EXTRAS: what the payment page shows about the card."""
    if not available(req):
        return {"card": {"enabled": False}}
    co = req.card_checkouts.first()
    if co and co.status == "pending":
        co = refresh(co)
        req.refresh_from_db(fields=["status", "message", "provider_ref"])
    p = PROVIDERS.get(conf("provider", req.entity_id))
    return {"card": {"enabled": p is not None and not p.missing(), "provider": p.label if p else "",
                     "demo": bool(p and p.demo), "status": co.status if co else None,
                     "message": co.message if co else "",
                     "redirect_url": co.redirect_url if co and co.status == "pending" else ""}}


def register() -> None:
    conn.register(CONNECTOR)
    if public not in mm.PUBLIC_EXTRAS:
        mm.PUBLIC_EXTRAS.append(public)
