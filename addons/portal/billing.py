"""Paying from the portal: a pending Payments record, or a sales invoice (school fees, rent, any invoice).

A sales invoice paid online becomes a Payments request (source « portal_sales », mobile money); when the
operator confirms it, the invoice is settled in Sales by `on_payment_confirmed`.
"""
from __future__ import annotations

import logging
from decimal import Decimal

from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import transaction

from omni.core.activation import is_enabled

SOURCE = "portal_sales"
SALES_OPEN = ("posted", "partial")
logger = logging.getLogger("omni.portal")


def online_payment(entity_id: int) -> bool:
    return is_enabled("payments_mobile_money", entity_id) and apps.is_installed("addons.payments_mobile_money") \
        and is_enabled("payments", entity_id)


class Payable:
    """How one kind of record is paid online: amount due, label, and what to do once the money arrived."""

    def __init__(self, *, source: str, due, label, settle, perms: tuple[str, ...] = ()):
        self.source, self.due, self.label, self.settle, self.perms = source, due, label, settle, perms


# kind (app_label.model) → Payable. Add-ons register theirs (rent calls, tickets…).
PAYABLES: dict[str, Payable] = {}


def payable(kind: str, obj) -> Decimal | None:
    """Amount still to pay online, or None when this record cannot be paid from the portal."""
    if kind == "omni_payments.payment":
        return obj.amount if obj.status == "pending" and obj.direction == "in" else None
    p = PAYABLES.get(kind)
    if p is None:
        return None
    due = p.due(obj)
    return due if due is not None and due > 0 else None


@transaction.atomic
def payment_for(contact, kind: str, obj):
    """The Payments record the customer pays: the record itself, or one opened for the amount due."""
    from modules.payments import services as payments
    from modules.payments.models import Payment
    due = payable(kind, obj)
    if due is None:
        raise ValidationError({"payment": ["Rien à payer en ligne pour cette fiche."]})
    if kind == "omni_payments.payment":
        return obj
    p = PAYABLES[kind]
    robot = _robot(obj.entity_id, p.perms)
    open_ = Payment.objects.filter(entity_id=obj.entity_id, source=p.source, source_ref=str(obj.pk),
                                   status="pending").first()
    if open_ and open_.amount == due:
        return open_
    if open_:
        from modules.payments.workflows import payment_flow
        payment_flow.run(open_, "cancel", actor=robot, data={"reason": "Montant dû modifié"})
    return payments.request_payment(entity_id=obj.entity_id, amount=due, method_code="mobile_money", actor=robot,
                                    source=p.source, source_ref=str(obj.pk), party_id=contact.pk,
                                    label=str(p.label(obj))[:200])


ROBOT = "omni.portal"


def _robot(entity_id: int, extra: tuple[str, ...] = ()):
    """Technical account that opens the payment the customer asked for: visible in the journal, cannot log in."""
    from django.contrib.auth import get_user_model

    from omni.core.models import Grant
    user, created = get_user_model().objects.get_or_create(username=ROBOT, defaults={
        "first_name": "Espace", "last_name": "client"})
    if created:
        user.set_unusable_password()
        user.save()
    for perm in ("payments.add_payment", "payments.cancel_payment", *extra):
        Grant.objects.get_or_create(user=user, entity_id=entity_id, permission=perm)
    return user


def on_payment_confirmed(event: str, payload: dict) -> None:
    """payments.payment.confirmed → settle the record the payment was opened for (idempotent)."""
    from modules.payments.models import Payment
    p = Payment.objects.filter(pk=payload.get("id")).first()
    if p is None:
        return
    for kind, spec in PAYABLES.items():
        if spec.source != p.source:
            continue
        model = apps.get_model(kind)
        obj = model._default_manager.filter(pk=p.source_ref, entity_id=p.entity_id).first()
        if obj is None or payable(kind, obj) is None:
            return
        try:
            spec.settle(obj, p, _robot(p.entity_id, spec.perms))
        except Exception:  # noqa: BLE001 — the payment stays confirmed; the record is settled by hand
            logger.exception("portal: %s %s not settled for payment %s", kind, obj.pk, p.pk)
        return


# ── Sales invoices (school fees and any invoice of the Sales module) ────────────────────────────

def _settle_invoice(doc, p, robot) -> None:
    from modules.sales import services as sales
    sales.register_payment(doc, amount=min(p.amount, doc.balance), method="mobile_money",
                           reference=p.number or p.reference, actor=robot)


PAYABLES["omni_sales.salesdocument"] = Payable(
    source=SOURCE,
    due=lambda d: d.balance if d.kind == "invoice" and d.state in SALES_OPEN else None,
    label=lambda d: f"Facture {d.number or d.pk}",
    settle=_settle_invoice,
)


def return_url(payment) -> str | None:
    """After paying: back to the order page (public sale) or to the customer space (anything else of the portal)."""
    if payment.source == "portal_order":
        from .models import OnlineOrder
        od = OnlineOrder.objects.filter(pk=payment.source_ref, entity_id=payment.entity_id).first()
        return f"/booking/{od.entity_id}/order/{od.token}" if od else None
    if payment.source in {p.source for p in PAYABLES.values()} or payment.party_id:
        from .services import NAME
        return f"/customer-portal/{payment.entity_id}" if is_enabled(NAME, payment.entity_id) else None
    return None
