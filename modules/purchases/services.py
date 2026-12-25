"""Module 18 Achats. Public interface: create_order(...), confirm(order), receive(order, quantities).

RG01 an order is confirmed with at least one line; RG02 a reception never exceeds what remains to receive;
RG03 stocked products are received into the order's warehouse at the order price (stock.move receipt);
RG04 a received or partially received order cannot be cancelled.
"""
from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from modules.stock import services as stock
from omni.core.settings import get_setting
from omni.sector import ZERO, D, RuleError, assign_number, cents, emit, transition

from .models import PurchaseLine, PurchaseOrder, SupplierPrice

S = PurchaseOrder.State


@transaction.atomic
def create_order(*, entity, supplier, lines: list[dict], actor=None, origin: str = "", confirm: bool = False,
                 warehouse=None) -> PurchaseOrder:
    po = PurchaseOrder.objects.create(entity=entity, supplier=supplier, date=timezone.localdate(),
                                      currency=entity.currency, origin=origin, warehouse=warehouse, created_by=actor)
    for spec in lines:
        product = spec.get("product")
        price = spec.get("unit_price")
        if price is None and product is not None:
            sp = SupplierPrice.objects.filter(supplier=supplier, product=product).first()
            price = sp.price if sp else (product.purchase_price or 0)
        PurchaseLine.objects.create(entity=entity, order=po, product=product, quantity=D(spec.get("quantity", 1)),
                                    label=spec.get("label") or (product.name if product else "—"),
                                    unit_price=D(price or 0))
    po.total = sum((cents(ln.quantity * ln.unit_price) for ln in po.lines.all()), ZERO)
    po.save()
    return confirm_order(po, actor=actor) if confirm else po


@transaction.atomic
def confirm_order(po: PurchaseOrder, *, actor=None) -> PurchaseOrder:
    if not po.lines.exists():
        raise RuleError("RG01", "Bon de commande sans ligne.")
    transition(po, S.CONFIRMED, allowed={S.DRAFT}, action="confirm")
    assign_number(po, name="purchases.order",
                  pattern=get_setting("purchases", "numbering.order_pattern", entity=po.entity))
    po.save()
    emit("purchase.confirmed", po)
    return po


@transaction.atomic
def receive(po: PurchaseOrder, *, actor=None, quantities: dict | None = None) -> PurchaseOrder:
    """`quantities` = {line_id: qty}; empty = receive everything that remains."""
    if po.state not in (S.CONFIRMED, S.PARTIAL):
        raise RuleError("RG02", "Seule une commande confirmée peut être réceptionnée.")
    for line in po.lines.select_related("product"):
        remaining = line.quantity - line.received
        q = D(quantities.get(str(line.pk), quantities.get(line.pk, 0))) if quantities else remaining
        if q < ZERO or q > remaining:
            raise RuleError("RG02", f"Ligne {line.label} : {remaining} restant à recevoir.")
        if q == ZERO:
            continue
        if line.product and line.product.kind == "product":
            stock.move(entity=po.entity, product=line.product, quantity=q, kind="receipt",
                       destination=po.warehouse, unit_cost=line.unit_price, reference=po.number, actor=actor)
        line.received += q
        line.save(update_fields=["received", "updated_at"])
    done = all(ln.received >= ln.quantity for ln in po.lines.all())
    po.state = S.RECEIVED if done else S.PARTIAL
    po.save(update_fields=["state", "updated_at"])
    emit("purchase.received", po, complete=done)
    return po


@transaction.atomic
def cancel_order(po: PurchaseOrder, *, actor=None) -> PurchaseOrder:
    transition(po, S.CANCELLED, allowed={S.DRAFT, S.CONFIRMED}, action="cancel")
    if any(ln.received for ln in po.lines.all()):
        raise RuleError("RG04", "Commande déjà partiellement reçue.")
    po.save(update_fields=["state", "updated_at"])
    return po
