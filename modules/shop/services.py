"""Module 44 Boutique.

RG01 a variant's price = template price + extra; its attribute set is unique per template;
RG02 the best active promotion of the day applies (product-specific or global, minimum quantity);
RG03 sales go through 20 Point de vente (stock, ticket, invoice); RG04 loyalty: 1 point per P01 currency
units spent, redeemable as a discount of 1 unit per point; RG05 reorder alerts come from 19 Stock rules.
"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from modules.pos import services as pos
from modules.products.models import Product
from modules.stock import services as stock
from omni.core.settings import get_setting
from omni.sector import ZERO, D, RuleError, emit

from .models import LoyaltyAccount, Promotion, Variant


@transaction.atomic
def create_variant(*, template: Product, attributes: dict, price_extra=0, barcode: str = "", actor=None) -> Variant:
    if Variant.objects.filter(template=template, attributes=attributes).exists():
        raise RuleError("RG01", "Cette déclinaison existe déjà.")
    suffix = "-".join(str(v) for v in attributes.values())
    p = Product.objects.create(entity=template.entity, code=f"{template.code}-{suffix}"[:40],
                               name=f"{template.name} {suffix}", unit=template.unit, kind=template.kind,
                               sale_price=template.sale_price + D(price_extra), category=template.category,
                               purchase_price=template.purchase_price, currency=template.currency, barcode=barcode)
    return Variant.objects.create(entity=template.entity, template=template, product=p, attributes=attributes,
                                  price_extra=D(price_extra), created_by=actor)


def best_discount(product: Product, quantity, on: dt.date | None = None) -> Decimal:
    on = on or timezone.localdate()
    tpl = Variant.objects.filter(product=product).values_list("template_id", flat=True).first()
    best = ZERO
    for p in Promotion.objects.filter(entity=product.entity, is_active=True, start_date__lte=on, end_date__gte=on,
                                      min_quantity__lte=quantity).prefetch_related("products"):
        ids = {x.pk for x in p.products.all()}
        if not ids or product.pk in ids or tpl in ids:
            best = max(best, p.percent)
    return best


@transaction.atomic
def sell(*, session, items: list[dict], payments: list[dict], customer=None, redeem_points: int = 0, actor=None):
    """`items` = [{product, quantity}]: promotions (RG02) and loyalty (RG04) applied, then pos.checkout (RG03)."""
    lines = [{"product": i["product"], "quantity": D(i.get("quantity", 1)),
              "discount_percent": best_discount(i["product"], D(i.get("quantity", 1)))} for i in items]
    account = LoyaltyAccount.objects.get_or_create(entity=session.entity, customer=customer)[0] if customer else None
    if redeem_points:
        if account is None or account.points < redeem_points:
            raise RuleError("RG04", "Points de fidélité insuffisants.")
        gross = sum((D(ln["product"].sale_price) * ln["quantity"] * (1 - ln["discount_percent"] / 100)
                     for ln in lines), ZERO)
        extra = min(Decimal("100"), D(redeem_points) * 100 / gross) if gross else ZERO
        for ln in lines:
            ln["discount_percent"] = min(Decimal("100"), ln["discount_percent"] + extra)
    order = pos.checkout(session, lines=lines, payments=payments, customer=customer, origin="shop", actor=actor)
    if account is not None:
        per = D(get_setting("shop", "loyalty.amount_per_point", entity=session.entity))
        account.points = account.points - redeem_points + (int(order.total / per) if per else 0)
        account.save(update_fields=["points", "updated_at"])
    emit("shop.sale_done", order, total=str(order.total))
    if stock.reorder_suggestions(session.entity):                       # RG05
        emit("shop.reorder_needed", order)
    return order
