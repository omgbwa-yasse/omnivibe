"""Module 45 Restaurant.

RG01 an order opens on a free table (which becomes occupied) or as takeaway; RG02 unavailable items cannot
be ordered; RG03 sending to the kitchen consumes the recipe ingredients from stock (19) and locks the line;
RG04 a sent line can only be cancelled with a reason (ingredients are recorded as loss);
RG05 kitchen states: new → sent → ready → served; RG06 food cost = Σ ingredient average cost × quantity,
margin = price − cost; RG07 payment goes through 20 Point de vente without moving the dish stock
(ingredients already consumed); the table is freed.
"""
from __future__ import annotations

from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from modules.pos import services as pos
from modules.stock import services as stock
from modules.stock.models import Quant
from omni.sector import ZERO, D, RuleError, emit, transition

from .models import MenuItem, OrderLine, RestaurantOrder, Table

K = OrderLine.Kitchen


@transaction.atomic
def open_order(*, entity, table: Table | None = None, covers: int = 1, waiter: str = "", actor=None):
    if table is not None:
        table = Table.objects.select_for_update().get(pk=table.pk)
        if table.state == "occupied":
            raise RuleError("RG01", f"La table {table.name} est occupée.")
        table.state = "occupied"
        table.save(update_fields=["state", "updated_at"])
    return RestaurantOrder.objects.create(entity=entity, table=table, covers=covers, waiter=waiter,
                                          takeaway=table is None, opened_at=timezone.now(), created_by=actor)


@transaction.atomic
def add_items(order: RestaurantOrder, *, items: list[dict], actor=None) -> list[OrderLine]:
    if order.state != "open":
        raise RuleError("RG01", "Commande close.")
    out = []
    for spec in items:
        item = spec["item"] if isinstance(spec["item"], MenuItem) else MenuItem.objects.get(pk=spec["item"])
        if not item.is_available:
            raise RuleError("RG02", f"{item.product.name} n'est pas disponible.")
        out.append(OrderLine.objects.create(entity=order.entity, order=order, item=item,
                                            quantity=D(spec.get("quantity", 1)), notes=spec.get("notes", ""),
                                            unit_price=item.product.sale_price))
    return out


def _consume(line: OrderLine, kind: str, actor=None) -> None:
    for r in line.item.recipe.select_related("ingredient"):
        stock.move(entity=line.entity, product=r.ingredient, quantity=r.quantity * line.quantity, kind=kind,
                   reference=f"restaurant:{line.order_id}", actor=actor)


@transaction.atomic
def send_to_kitchen(order: RestaurantOrder, *, actor=None) -> int:
    n = 0
    for line in order.lines.filter(kitchen_state=K.NEW):
        _consume(line, "consumption", actor)
        line.kitchen_state, line.sent_at = K.SENT, timezone.now()
        line.save(update_fields=["kitchen_state", "sent_at", "updated_at"])
        n += 1
    if n:
        emit("restaurant.order_sent", order, lines=n)
    return n


@transaction.atomic
def mark_line(line: OrderLine, *, to: str, actor=None) -> OrderLine:
    allowed = {K.READY: {K.SENT}, K.SERVED: {K.READY}}[to]
    transition(line, to, allowed=allowed, action=to, field="kitchen_state")
    line.save(update_fields=["kitchen_state", "updated_at"])
    if to == K.READY:
        emit("restaurant.order_ready", line.order, line_id=line.pk)
    return line


@transaction.atomic
def cancel_line(line: OrderLine, *, reason: str = "", actor=None) -> OrderLine:
    if line.kitchen_state != K.NEW:
        if not reason.strip():
            raise RuleError("RG04", "Motif obligatoire pour annuler un plat déjà envoyé.", "reason")
    transition(line, K.CANCELLED, allowed={K.NEW, K.SENT, K.READY}, action="cancel", field="kitchen_state")
    line.notes = f"{line.notes} [annulé : {reason}]".strip()
    line.save(update_fields=["kitchen_state", "notes", "updated_at"])
    return line


def kitchen_queue(entity, station=None) -> list[OrderLine]:
    qs = OrderLine.objects.filter(entity=entity, kitchen_state=K.SENT).select_related("item__product", "order__table")
    if station is not None:
        qs = qs.filter(item__station=station)
    return list(qs.order_by("sent_at"))


def food_cost(item: MenuItem) -> dict:
    cost = ZERO
    for r in item.recipe.select_related("ingredient"):
        quants = Quant.objects.filter(product=r.ingredient)
        avg = max((q.average_cost for q in quants), default=None) or D(r.ingredient.purchase_price or 0)
        cost += avg * r.quantity
    price = item.product.sale_price
    return {"cost": cost.quantize(Decimal("0.01")), "price": price,
            "margin": (price - cost).quantize(Decimal("0.01")),
            "cost_ratio": int(cost * 100 / price) if price else None}


@transaction.atomic
def pay(order: RestaurantOrder, *, session, payments: list[dict], customer=None, actor=None) -> RestaurantOrder:
    lines = list(order.lines.exclude(kitchen_state=K.CANCELLED).select_related("item__product"))
    if not lines:
        raise RuleError("RG07", "Aucun plat à encaisser.")
    order.pos_order = pos.checkout(session, payments=payments, customer=customer, origin=f"restaurant:{order.pk}",
                                   actor=actor, lines=[{"product": ln.item.product, "quantity": ln.quantity,
                                                        "unit_price": ln.unit_price, "stock": False}
                                                       for ln in lines])
    transition(order, "paid", allowed={"open"}, action="pay")
    order.save()
    if order.table_id:
        Table.objects.filter(pk=order.table_id).update(state="free")
    emit("restaurant.order_paid", order, total=str(order.pos_order.total))
    return order
