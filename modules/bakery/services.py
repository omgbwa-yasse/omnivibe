"""Module 54 Boulangerie.

RG01 production needs every ingredient in stock (batches × quantity per batch); RG02 producing consumes
the ingredients and enters the finished product in a lot `<date>-<order>` with best-before = date + shelf
life; RG03 a done order is locked; RG04 losses leave stock (kind loss) with a reason; RG05 the daily report
gives produced, sold (pos issues), lost and loss rate per product.
"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from modules.stock import services as stock
from modules.stock.models import StockMove
from omni.sector import ZERO, D, RuleError, emit, transition

from .models import LossRecord, ProductionOrder, Recipe


def requirements(recipe: Recipe, batches) -> list[tuple]:
    return [(i.product, i.quantity * D(batches)) for i in recipe.ingredients.select_related("product")]


@transaction.atomic
def produce(po: ProductionOrder, *, actor=None) -> ProductionOrder:
    transition(po, ProductionOrder.State.DONE, allowed={ProductionOrder.State.PLANNED}, action="produce")
    missing = [f"{p.name} ({stock.available(p)}/{q})" for p, q in requirements(po.recipe, po.batches)
               if stock.available(p) < q]
    if missing:
        raise RuleError("RG01", "Ingrédients insuffisants : " + ", ".join(missing))
    for p, q in requirements(po.recipe, po.batches):
        stock.move(entity=po.entity, product=p, quantity=q, kind="consumption", reference=f"bakery:{po.pk}",
                   actor=actor)
    po.produced_quantity = po.recipe.batch_yield * po.batches
    po.lot = stock.get_lot(po.entity, po.recipe.product, f"{po.date:%Y%m%d}-{po.pk}", produced_on=po.date,
                           expiry_date=po.date + dt.timedelta(days=po.recipe.shelf_life_days))
    cost = sum((D(p.purchase_price or 0) * q for p, q in requirements(po.recipe, po.batches)), ZERO)
    stock.move(entity=po.entity, product=po.recipe.product, quantity=po.produced_quantity, kind="production",
               lot=po.lot, unit_cost=(cost / po.produced_quantity).quantize(Decimal("0.01")),
               reference=f"bakery:{po.pk}", actor=actor)
    po.save()
    emit("bakery.produced", po, quantity=str(po.produced_quantity))
    return po


@transaction.atomic
def record_loss(*, entity, product, quantity, reason: str, lot=None, actor=None) -> LossRecord:
    stock.move(entity=entity, product=product, quantity=quantity, kind="loss", lot=lot, reason=reason, actor=actor)
    rec = LossRecord.objects.create(entity=entity, product=product, lot=lot, quantity=D(quantity), reason=reason,
                                    date=timezone.localdate(), created_by=actor)
    emit("bakery.loss_recorded", rec, reason=reason)
    return rec


def daily_report(entity, day: dt.date) -> list[dict]:
    out = []
    for r in Recipe.objects.filter(entity=entity).select_related("product"):
        produced = sum((o.produced_quantity for o in r.orders.filter(date=day, state="done")), ZERO)
        sold = sum((m.quantity for m in StockMove.objects.filter(product=r.product, kind="issue", date__date=day)),
                   ZERO)
        lost = sum((x.quantity for x in LossRecord.objects.filter(product=r.product, date=day)), ZERO)
        if produced or sold or lost:
            out.append({"product": r.product.name, "produced": produced, "sold": sold, "lost": lost,
                        "loss_rate": int(lost * 100 / produced) if produced else None})
    return out
