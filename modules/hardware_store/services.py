"""Module 56 Quincaillerie.

RG01 a quantity in a sale unit is converted to stock units (× factor); RG02 price: the sale unit's own price
if set, else the best quantity tier reached, else the product price; RG03 credit sales need a non-blocked
account and outstanding + this sale ≤ limit; overdue invoices (> max days) block new credit;
RG04 repayments settle the oldest invoices first.
"""
from __future__ import annotations

import datetime as dt

from django.db import transaction
from django.utils import timezone

from modules.pos import services as pos
from modules.sales import services as sales
from modules.sales.models import SalesDocument
from omni.sector import ZERO, D, RuleError, emit

from .models import CreditAccount, PriceTier, SaleUnit


def line_for(product, quantity, unit: SaleUnit | None = None) -> dict:
    stock_qty = D(quantity) * (unit.factor if unit else 1)
    if unit and unit.price is not None:
        price = unit.price / unit.factor
    else:
        tier = PriceTier.objects.filter(product=product, min_quantity__lte=stock_qty).order_by("-min_quantity").first()
        price = tier.unit_price if tier else product.sale_price
    label = f"{product.name} — {quantity} {unit.name}" if unit else product.name
    return {"product": product, "quantity": stock_qty, "unit_price": price.quantize(D("0.01")), "label": label}


def outstanding(customer) -> tuple:
    invoices = SalesDocument.objects.filter(customer=customer, kind="invoice", state__in=["posted", "partial"])
    overdue = [i for i in invoices if i.due_date and i.due_date < timezone.localdate()]
    return sum((i.balance for i in invoices), ZERO), overdue


@transaction.atomic
def sell(*, session, items: list[dict], payments: list[dict], customer=None, actor=None):
    """`items` = [{product, quantity, unit?: SaleUnit}]; a {"method": "credit"} payment uses the account."""
    lines = [line_for(i["product"], i.get("quantity", 1), i.get("unit")) for i in items]
    credit = sum((D(p["amount"]) for p in payments if p.get("method") == "credit"), ZERO)
    if credit:
        acc = CreditAccount.objects.filter(customer=customer).first() if customer else None
        if acc is None or acc.blocked:
            raise RuleError("RG03", "Aucun compte crédit actif pour ce client.")
        due, overdue = outstanding(customer)
        if overdue:
            raise RuleError("RG03", f"{len(overdue)} facture(s) en retard : crédit suspendu.")
        if due + credit > acc.limit:
            raise RuleError("RG03", f"Plafond de crédit dépassé ({acc.limit - due} disponible).")
    order = pos.checkout(session, lines=lines, payments=payments, customer=customer, origin="hardware", actor=actor)
    if credit:
        acc = CreditAccount.objects.get(customer=customer)
        order.invoice.due_date = timezone.localdate() + dt.timedelta(days=acc.max_days)
        order.invoice.save(update_fields=["due_date"])
    emit("hardware.sale_done", order, credit=str(credit))
    return order


@transaction.atomic
def repay(*, customer, amount, method: str = "cash", actor=None) -> list:
    left, paid = D(amount), []
    for inv in SalesDocument.objects.filter(customer=customer, kind="invoice",
                                            state__in=["posted", "partial"]).order_by("date", "id"):
        if left <= ZERO:
            break
        part = min(left, inv.balance)
        sales.register_payment(inv, amount=part, method=method, actor=actor)
        paid.append(inv.number)
        left -= part
    if left > ZERO:
        raise RuleError("RG04", f"Le montant dépasse l'encours de {left}.", "amount")
    emit("hardware.credit_repaid", CreditAccount.objects.get(customer=customer), amount=str(amount))
    return paid
