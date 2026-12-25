"""Add-on payments_mobile_money — payment links paid by mobile money.

1. Staff make a link for a pending incoming payment (`create_link`), and send it to the customer.
2. The customer opens /payer/<token>, gives a number and an operator (`start`); the operator asks them to
   validate on their phone, or sends them to its own page.
3. Omni looks at the operator's answer (`refresh`: after a callback, from the page, every 2 minutes) and
   confirms the payment in module Payments, as the entity's « Opérateur mobile money » account (journal).
"""
from __future__ import annotations

import datetime as dt
import os
import re

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from modules.payments import services as pay
from modules.payments.models import Payment
from omni.core import audit
from omni.core.models import Grant
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

from .models import MobileMoneyRequest as R
from .providers import PROVIDERS, ProviderError

M = "payments_mobile_money"
PHONE = re.compile(r"^\+?\d{8,15}$")
MAX_ATTEMPTS = 5
ROBOT = "omni.mobile-money"


def _p(key: str, entity_id: int):
    return get_setting(M, key, entity=entity_id)


def provider_of(entity_id: int):
    return PROVIDERS[_p("provider", entity_id)]


# Other ways to pay the same link (e.g. payments_card): fn(req) -> dict added to the public page's data.
PUBLIC_EXTRAS: list = []


# Where the customer goes back after paying: fn(payment) -> relative URL or None (e.g. the portal's order page).
RETURN_URLS: list = []


def return_url(payment: Payment) -> str:
    for fn in RETURN_URLS:
        url = fn(payment)
        if url and url.startswith("/"):
            return url
    return ""


def web_url(req: R) -> str:
    return f"{os.environ.get('OMNI_PUBLIC_WEB_URL', 'http://localhost:3000').rstrip('/')}/payer/{req.token}"


def robot(entity_id: int):
    """Technical account that confirms what the operator validated: visible in the journal, cannot log in."""
    User = get_user_model()
    user, created = User.objects.get_or_create(username=ROBOT, defaults={"first_name": "Opérateur",
                                                                           "last_name": "mobile money"})
    if created:
        user.set_unusable_password()
        user.save()
    for perm in ("payments.confirm_payment",):
        Grant.objects.get_or_create(user=user, entity_id=entity_id, permission=perm)
    return user


# ── Staff ───────────────────────────────────────────────────────────────────────────────────────

def create_link(*, actor, payment: Payment) -> R:
    ensure_perm(actor, "payments.add_payment", entity_id=payment.entity_id)
    return _new_link(actor, payment)


def link_for_customer(payment: Payment) -> R:
    """The customer pays from the portal: the payment is theirs (checked by the caller), the robot creates the link."""
    return _new_link(robot(payment.entity_id), payment)


def _new_link(actor, payment: Payment) -> R:
    if payment.status != "pending" or payment.direction != "in":
        raise ValidationError({"payment": ["Seul un encaissement en attente peut être payé par mobile money."]})
    live = payment.mobile_money.filter(status__in=["waiting", "sent"], expires_at__gt=timezone.now()).first()
    if live:
        return live
    hours = int(_p("link_validity_hours", payment.entity_id))
    req = R.objects.create(entity_id=payment.entity_id, payment=payment, provider=_p("provider", payment.entity_id),
                           expires_at=timezone.now() + dt.timedelta(hours=hours), created_by=actor)
    audit.log(actor=actor, action="mobile_money.link", obj=payment, data={"request": req.pk})
    return req


def requests_for(*, actor, payment: Payment):
    ensure_perm(actor, "payments.view_payment", entity_id=payment.entity_id)
    return payment.mobile_money.all()


# ── Customer (public page) ──────────────────────────────────────────────────────────────────────

def by_token(token) -> R:
    req = R.objects.select_related("payment", "entity").filter(token=token).first()
    if req is None:
        raise ValidationError({"token": ["Lien de paiement inconnu."]})
    if req.status in ("waiting", "sent") and req.expires_at <= timezone.now():
        req.status, req.message = "expired", "Le lien a expiré."
        req.save(update_fields=["status", "message", "updated_at"])
    return req


def start(req: R, *, phone: str, operator: str, return_url: str = "") -> R:
    if req.status not in ("waiting", "failed"):
        raise ValidationError({"status": [req.message or "Ce paiement n'attend plus de validation."]})
    if req.payment.status != "pending":
        raise ValidationError({"status": ["Ce paiement est déjà réglé ou annulé."]})
    phone = re.sub(r"[\s.\-]", "", phone or "")
    if not PHONE.match(phone):
        raise ValidationError({"phone": ["Numéro invalide : 8 à 15 chiffres, avec l'indicatif (ex. 237 6…)."]})
    provider = PROVIDERS[req.provider]
    if operator not in provider.operators:
        raise ValidationError({"operator": ["Opérateur non proposé pour ce paiement."]})
    if req.attempts >= MAX_ATTEMPTS:
        raise ValidationError({"status": ["Trop de tentatives : demandez un nouveau lien."]})
    req.phone, req.operator, req.attempts = phone, operator, req.attempts + 1
    try:
        started = provider.start(req, sandbox=bool(_p("sandbox", req.entity_id)), return_url=return_url or web_url(req))
    except (ProviderError, OSError) as e:
        req.message = str(e)[:300]
        req.save()
        raise ValidationError({"status": [f"L'opérateur n'a pas pu être joint : {req.message}"]}) from e
    req.provider_ref, req.status, req.message = started.ref, "sent", started.redirect_url
    req.save()
    return req


def demo_answer(req: R, ok: bool) -> R:
    """Demo provider only: play the customer's phone."""
    if req.provider != "demo" or req.status != "sent":
        raise ValidationError({"status": ["Simulation impossible pour ce paiement."]})
    req.message = "demo:ok" if ok else "demo:ko"
    req.save(update_fields=["message", "updated_at"])
    return refresh(req)


# ── Operator's answer ───────────────────────────────────────────────────────────────────────────

def refresh(req: R) -> R:
    """Ask the operator where the payment stands; confirm or fail it in module Payments (idempotent)."""
    if req.status != "sent":
        return req
    try:
        state = PROVIDERS[req.provider].status(req, sandbox=bool(_p("sandbox", req.entity_id)))
    except (ProviderError, OSError):
        return req
    if state.status == "sent":
        return req
    with transaction.atomic():
        req = R.objects.select_for_update().select_related("payment").get(pk=req.pk)
        if req.status != "sent":
            return req
        actor = robot(req.entity_id)
        if state.status == "successful":
            if req.payment.status == "pending":
                pay.confirm_payment(payment=req.payment, actor=actor, reference=req.provider_ref[:100])
            req.status, req.message = "successful", ""
        else:
            req.status, req.message = "failed", (state.message or "Paiement refusé.")[:300]
        req.save()
    return req


def refresh_pending() -> int:
    n = 0
    now = timezone.now()
    R.objects.filter(status__in=["waiting", "sent"], expires_at__lte=now).update(status="expired",
                                                                               message="Le lien a expiré.")
    for req in R.objects.filter(status="sent").select_related("payment")[:200]:
        if refresh(req).status != "sent":
            n += 1
    return n


def on_callback(provider: str, ref_hint: str) -> None:
    """A callback says « look again »: nothing in it is trusted, the status is read back from the operator."""
    qs = R.objects.filter(provider=provider, status="sent")
    if ref_hint:
        qs = qs.filter(provider_ref__startswith=ref_hint.split("|")[0])
    for req in qs[:20]:
        refresh(req)
