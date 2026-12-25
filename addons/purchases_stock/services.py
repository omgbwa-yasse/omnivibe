"""Restocking. Public interfaces only: stock.services.reorder_suggestions, purchases.services.create_order.

RG01 to order = maximum of the rule − available − already on order (confirmed or partly received lines still to
receive, and draft restocking orders), never below the supplier's minimum quantity. RG02 supplier = the lowest
price (P02 = price) or the shortest lead time (P02 = lead_time) among the supplier prices of the product; a product
without supplier price is listed apart, never ordered. RG03 one draft order per supplier and warehouse, origin
« reassort »; a later run updates that draft instead of creating another one. RG04 nothing is confirmed by the
add-on: a buyer checks and confirms the drafts."""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

from django.db import transaction
from django.db.models import F, Sum

from modules.products.models import Product
from modules.purchases import services as purchases
from modules.purchases.models import PurchaseLine, PurchaseOrder, SupplierPrice
from modules.stock import services as stock
from modules.stock.models import Warehouse
from omni.core.activation import is_enabled
from omni.core.settings import get_setting

NAME = "purchases_stock"
ORIGIN = "reassort"
ZERO = Decimal(0)


def n(d) -> str:
    """Quantity as typed: 46, 2.5 (no trailing zeros)."""
    d = Decimal(d)
    return format(d.quantize(Decimal(1)) if d == d.to_integral() else d.normalize(), "f")


def on_order(entity, product_id, warehouse_id) -> Decimal:
    open_lines = PurchaseLine.objects.filter(
        entity=entity, product_id=product_id, order__state__in=("confirmed", "partial"),
        order__warehouse_id=warehouse_id).aggregate(q=Sum(F("quantity") - F("received")))["q"] or ZERO
    drafts = PurchaseLine.objects.filter(entity=entity, product_id=product_id, order__state="draft",
                                         order__origin=ORIGIN, order__warehouse_id=warehouse_id) \
        .aggregate(q=Sum("quantity"))["q"] or ZERO
    return Decimal(open_lines) + Decimal(drafts)


def best_price(entity, product) -> SupplierPrice | None:
    prices = SupplierPrice.objects.filter(entity=entity, product=product).select_related("supplier")
    if get_setting(NAME, "supplier_choice", entity=entity) == "lead_time":
        return prices.order_by("lead_days", "price").first()
    return prices.order_by("price", "lead_days").first()


def proposal(entity, product_ids: set[str] | None = None, *, include_drafts: bool = True) -> dict:
    """RG01 / RG02 — what to order, by supplier; products without supplier apart."""
    by_supplier: dict = defaultdict(list)
    orphans = []
    for s in stock.reorder_suggestions(entity):
        if product_ids and s["product_id"] not in product_ids:
            continue
        product = Product.objects.get(pk=s["product_id"])
        pending = on_order(entity, product.pk, s["warehouse_id"])
        if not include_drafts:
            pending -= PurchaseLine.objects.filter(entity=entity, product=product, order__state="draft",
                                                   order__origin=ORIGIN,
                                                   order__warehouse_id=s["warehouse_id"]).aggregate(
                q=Sum("quantity"))["q"] or ZERO
        need = Decimal(s["order"]) - pending
        if need <= ZERO:
            continue
        price = best_price(entity, product)
        row = {"product_id": str(product.pk), "product": product.name, "code": product.code,
               "warehouse_id": s["warehouse_id"], "available": n(s["available"]), "on_order": n(pending),
               "quantity": n(need)}
        if price is None:
            orphans.append(row)
            continue
        qty = max(need, price.minimum_quantity)
        row.update({"quantity": n(qty), "unit_price": str(price.price), "lead_days": price.lead_days,
                    "amount": str((qty * price.price).quantize(Decimal("0.01")))})
        by_supplier[(price.supplier_id, s["warehouse_id"])].append((price.supplier, row))
    groups = []
    for (supplier_id, wh_id), items in by_supplier.items():
        rows = [r for _s, r in items]
        groups.append({"supplier_id": str(supplier_id), "supplier": items[0][0].name, "warehouse_id": wh_id,
                       "warehouse": str(Warehouse.objects.get(pk=wh_id)), "lines": rows,
                       "total": str(sum((Decimal(r["amount"]) for r in rows), ZERO))})
    groups.sort(key=lambda g: g["supplier"])
    return {"suppliers": groups, "without_supplier": orphans}


@transaction.atomic
def create_orders(entity, *, actor=None, product_ids: set[str] | None = None) -> list[PurchaseOrder]:
    """RG03 / RG04 — draft orders, one per supplier and warehouse; an existing restocking draft is updated."""
    out = []
    for g in proposal(entity, product_ids, include_drafts=False)["suppliers"]:
        po = PurchaseOrder.objects.filter(entity=entity, state="draft", origin=ORIGIN, supplier_id=g["supplier_id"],
                                          warehouse_id=g["warehouse_id"]).first()
        if po is None:
            from modules.contacts.models import Contact

            po = purchases.create_order(entity=entity, supplier=Contact.objects.get(pk=g["supplier_id"]),
                                        warehouse=Warehouse.objects.get(pk=g["warehouse_id"]), origin=ORIGIN,
                                        actor=actor, lines=[{"product": Product.objects.get(pk=r["product_id"]),
                                                             "quantity": r["quantity"],
                                                             "unit_price": r["unit_price"]} for r in g["lines"]])
        else:
            for r in g["lines"]:
                line = po.lines.filter(product_id=r["product_id"]).first()
                if line:
                    line.quantity, line.unit_price = Decimal(r["quantity"]), Decimal(r["unit_price"])
                    line.save(update_fields=["quantity", "unit_price", "updated_at"])
                else:
                    product = Product.objects.get(pk=r["product_id"])
                    PurchaseLine.objects.create(entity=entity, order=po, product=product, label=product.name,
                                                quantity=Decimal(r["quantity"]), unit_price=Decimal(r["unit_price"]))
            po.total = sum(((ln.quantity * ln.unit_price).quantize(Decimal("0.01")) for ln in po.lines.all()), ZERO)
            po.save(update_fields=["total", "updated_at"])
        out.append(po)
    return out


def on_below_minimum(event: str, payload: dict) -> None:
    entity_id = payload.get("entity_id")
    if not entity_id or not is_enabled(NAME, entity_id) or not get_setting(NAME, "auto_draft", entity=entity_id):
        return
    from omni.core.models import Entity

    create_orders(Entity.objects.get(pk=entity_id), product_ids={str(payload.get("product_id"))})
