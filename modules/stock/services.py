"""Module 19 Stock services. Public interface for the other modules:

    move(entity=, product=, quantity=, kind=, source=None, destination=None, lot=None, unit_cost=None,
         reference="", reason="", actor=None) -> StockMove
    available(product, warehouse=None, lot=None) -> Decimal
    default_warehouse(entity) -> Warehouse
    get_lot(entity, product, code, expiry_date=None) -> Lot

RG01 quantity > 0; RG02 receipt/production/return need a destination, issue/loss/consumption a source,
transfer both (different); RG03 no negative stock unless P01; RG04 average cost updated on entries;
RG05 expired lots cannot be issued or sold; RG06 crossing the reorder minimum emits stock.below_minimum;
RG07 a validated inventory creates one adjustment per difference and is locked.
"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import ZERO, D, RuleError, emit, transition

from .models import Inventory, InventoryLine, Lot, Quant, ReorderRule, StockMove, Warehouse

K = StockMove.Kind
IN_KINDS = {K.RECEIPT, K.PRODUCTION, K.RETURN}
OUT_KINDS = {K.ISSUE, K.LOSS, K.CONSUMPTION}


def default_warehouse(entity) -> Warehouse:
    wh = Warehouse.objects.filter(entity=entity, is_default=True).first()
    if wh:
        return wh
    wh, _ = Warehouse.objects.get_or_create(entity=entity, code="main",
                                            defaults={"name": "Magasin principal", "is_default": True})
    return wh


def get_lot(entity, product, code: str, expiry_date=None, produced_on=None) -> Lot:
    lot, _ = Lot.objects.get_or_create(entity=entity, product=product, code=code,
                                       defaults={"expiry_date": expiry_date, "produced_on": produced_on})
    return lot


def available(product, warehouse=None, lot=None) -> Decimal:
    qs = Quant.objects.filter(product=product)
    if warehouse is not None:
        qs = qs.filter(warehouse=warehouse)
    if lot is not None:
        qs = qs.filter(lot=lot)
    return sum((q.quantity for q in qs), ZERO)


def _quant(product, warehouse, lot) -> Quant:
    q = Quant.objects.select_for_update().filter(product=product, warehouse=warehouse, lot=lot).first()
    return q or Quant.objects.create(entity=warehouse.entity, product=product, warehouse=warehouse, lot=lot)


@transaction.atomic
def move(*, entity, product, quantity, kind: str, source: Warehouse | None = None,
         destination: Warehouse | None = None, lot: Lot | None = None, unit_cost=None, reference: str = "",
         reason: str = "", actor=None, check_expiry: bool = True) -> StockMove:
    quantity = D(quantity)
    if quantity <= ZERO:
        raise RuleError("RG01", "La quantité doit être positive.", "quantity")
    if kind in IN_KINDS:
        destination = destination or default_warehouse(entity)
        source = None
    elif kind in OUT_KINDS:
        source = source or default_warehouse(entity)
        destination = None
    elif kind == K.TRANSFER:
        if not source or not destination or source == destination:
            raise RuleError("RG02", "Un transfert exige deux magasins différents.")
    elif kind != K.ADJUSTMENT:
        raise RuleError("RG02", f"Type de mouvement inconnu : {kind}.")
    if source and kind != K.ADJUSTMENT:
        if check_expiry and lot and lot.expiry_date and lot.expiry_date < timezone.localdate() and kind == K.ISSUE:
            raise RuleError("RG05", f"Le lot {lot.code} est périmé.")
        q = _quant(product, source, lot)
        if q.quantity < quantity and not get_setting("stock", "moves.allow_negative", entity=entity):
            raise RuleError("RG03", f"Stock insuffisant pour {product} ({q.quantity} disponible).", "quantity")
        q.quantity -= quantity
        q.save(update_fields=["quantity", "updated_at"])
        cost = q.average_cost
        _check_minimum(product, source)
    else:
        cost = ZERO
    if destination:
        q = _quant(product, destination, lot)
        incoming = D(unit_cost) if unit_cost is not None else (cost or D(product.purchase_price or 0))
        total = q.quantity + quantity
        if total > ZERO:   # RG04 weighted average cost
            q.average_cost = ((q.quantity * q.average_cost + quantity * incoming) / total).quantize(Decimal("0.01"))
        q.quantity = total
        q.save(update_fields=["quantity", "average_cost", "updated_at"])
        cost = incoming
    m = StockMove.objects.create(entity=entity, kind=kind, product=product, quantity=quantity, source=source,
                                 destination=destination, lot=lot, unit_cost=cost or ZERO, date=timezone.now(),
                                 reference=reference, reason=reason, created_by=actor)
    emit("stock.moved", m, kind=kind, product_id=str(product.pk), quantity=str(quantity))
    return m


@transaction.atomic
def adjust(*, entity, product, warehouse: Warehouse, new_quantity, lot=None, reason: str = "", actor=None):
    q = _quant(product, warehouse, lot)
    diff = D(new_quantity) - q.quantity
    if diff == ZERO:
        return None
    q.quantity = D(new_quantity)
    q.save(update_fields=["quantity", "updated_at"])
    return StockMove.objects.create(entity=entity, kind=K.ADJUSTMENT, product=product, quantity=diff,
                                    source=warehouse if diff < 0 else None,
                                    destination=warehouse if diff > 0 else None, lot=lot,
                                    unit_cost=q.average_cost, date=timezone.now(), reason=reason, created_by=actor)


def _check_minimum(product, warehouse) -> None:
    rule = ReorderRule.objects.filter(product=product, warehouse=warehouse).first()
    if rule and available(product, warehouse) < rule.minimum:
        emit("stock.below_minimum", rule, product_id=str(product.pk),
             suggested=str(rule.maximum - available(product, warehouse)))


def reorder_suggestions(entity) -> list[dict]:
    out = []
    for r in ReorderRule.objects.filter(entity=entity).select_related("product", "warehouse"):
        have = available(r.product, r.warehouse)
        if have < r.minimum:
            out.append({"product_id": str(r.product_id), "warehouse_id": r.warehouse_id,
                        "available": have, "order": r.maximum - have})
    return out


@transaction.atomic
def start_inventory(warehouse: Warehouse, *, actor=None, products=None) -> Inventory:
    inv = Inventory.objects.create(entity=warehouse.entity, warehouse=warehouse, date=timezone.localdate(),
                                   created_by=actor)
    quants = Quant.objects.filter(warehouse=warehouse)
    if products is not None:
        quants = quants.filter(product__in=products)
    for q in quants:
        InventoryLine.objects.create(entity=inv.entity, inventory=inv, product=q.product, lot=q.lot,
                                     theoretical=q.quantity, counted=q.quantity)
    return inv


@transaction.atomic
def validate_inventory(inv: Inventory, *, actor=None) -> Inventory:
    transition(inv, "validated", allowed={"draft"}, action="validate")
    for line in inv.lines.select_related("product"):
        adjust(entity=inv.entity, product=line.product, warehouse=inv.warehouse, lot=line.lot,
               new_quantity=line.counted, reason=f"Inventaire #{inv.pk}", actor=actor)
    inv.save(update_fields=["state", "updated_at"])
    emit("stock.inventory_validated", inv)
    return inv


def expiring_lots(entity, within_days: int = 30) -> list[Lot]:
    limit = timezone.localdate() + dt.timedelta(days=within_days)
    return [lot for lot in Lot.objects.filter(entity=entity, expiry_date__lte=limit)
            if available(lot.product, lot=lot) > ZERO]
