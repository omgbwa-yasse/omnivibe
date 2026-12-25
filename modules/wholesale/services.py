"""Module 90 Grossiste / distribution.

RG01 price for a customer: its price list item for the quantity reached, else product price minus the list's
default discount; RG02 loading a tour transfers stock to the rep's van; RG03 sales on tour leave the van and
are invoiced to the customer; RG04 closing a tour unloads what remains back to the main warehouse and
computes the rep commission; RG05 a return never exceeds the invoiced quantity; when accepted, a credit note
is issued and resellable goods go back to stock (else they are recorded as a loss).
"""
from __future__ import annotations

from decimal import Decimal

from django.db import transaction

from modules.sales import services as sales
from modules.stock import services as stock
from omni.sector import ZERO, D, RuleError, cents, emit, transition

from .models import CustomerReturn, PriceList, PriceListItem, Tour


def price_for(customer, product, quantity=1) -> Decimal:
    for pl in PriceList.objects.filter(customers=customer):
        item = PriceListItem.objects.filter(price_list=pl, product=product, min_quantity__lte=D(quantity)) \
            .order_by("-min_quantity").first()
        if item:
            return item.price
        if pl.default_discount:
            return cents(product.sale_price * (1 - pl.default_discount / 100))
    return product.sale_price


@transaction.atomic
def load_tour(tour: Tour, *, items: list[dict], actor=None) -> Tour:
    transition(tour, "loaded", allowed={"planned"}, action="load")
    if tour.rep.van is None:
        raise RuleError("RG02", "Le commercial n'a pas de véhicule (magasin) affecté.")
    main = stock.default_warehouse(tour.entity)
    for i in items:
        stock.move(entity=tour.entity, product=i["product"], quantity=i["quantity"], kind="transfer", source=main,
                   destination=tour.rep.van, reference=f"tour:{tour.pk}", actor=actor)
        tour.loaded[str(i["product"].pk)] = str(D(tour.loaded.get(str(i["product"].pk), 0)) + D(i["quantity"]))
    tour.save()
    emit("wholesale.tour_started", tour)
    return tour


@transaction.atomic
def sell_on_tour(tour: Tour, *, customer, items: list[dict], cash=0, actor=None):
    if tour.state != "loaded":
        raise RuleError("RG03", "La tournée n'est pas en cours.")
    lines = []
    for i in items:
        stock.move(entity=tour.entity, product=i["product"], quantity=i["quantity"], kind="issue",
                   source=tour.rep.van, reference=f"tour:{tour.pk}", actor=actor)
        lines.append({"product": i["product"], "quantity": i["quantity"],
                      "unit_price": price_for(customer, i["product"], i["quantity"])})
    inv = sales.create_invoice(entity=tour.entity, customer=customer, lines=lines, origin=f"tour:{tour.pk}",
                               actor=actor)
    if D(cash):
        sales.register_payment(inv, amount=min(D(cash), inv.total), method="cash", actor=actor)
        tour.collected += min(D(cash), inv.total)
    tour.sold_amount += inv.total
    tour.save(update_fields=["sold_amount", "collected", "updated_at"])
    return inv


@transaction.atomic
def close_tour(tour: Tour, *, actor=None) -> dict:
    transition(tour, "closed", allowed={"loaded"}, action="close")
    main = stock.default_warehouse(tour.entity)
    from modules.stock.models import Quant
    for q in Quant.objects.filter(warehouse=tour.rep.van, quantity__gt=0).select_related("product"):
        stock.move(entity=tour.entity, product=q.product, quantity=q.quantity, kind="transfer",
                   source=tour.rep.van, destination=main, reference=f"tour:{tour.pk}:unload", actor=actor)
    tour.save()
    commission = cents(tour.sold_amount * tour.rep.commission_percent / 100)
    emit("wholesale.tour_closed", tour, sold=str(tour.sold_amount), commission=str(commission))
    return {"sold": str(tour.sold_amount), "collected": str(tour.collected), "commission": str(commission)}


@transaction.atomic
def process_return(ret: CustomerReturn, *, accept: bool = True, actor=None) -> CustomerReturn:
    if not accept:
        transition(ret, "refused", allowed={"pending"}, action="refuse")
        ret.save()
        return ret
    sold = sum((ln.quantity for ln in ret.invoice.lines.filter(product=ret.product)), ZERO)
    returned = sum((r.quantity for r in CustomerReturn.objects.filter(invoice=ret.invoice, product=ret.product,
                                                                       state="accepted")), ZERO)
    if ret.quantity + returned > sold:
        raise RuleError("RG05", f"Retour supérieur à la quantité facturée ({sold - returned} possible).")
    transition(ret, "accepted", allowed={"pending"}, action="accept")
    line = ret.invoice.lines.filter(product=ret.product).first()
    ret.credit_note = sales.credit_note(ret.invoice, amount=cents(line.unit_price * ret.quantity),
                                        reason=f"Retour {ret.get_reason_display()}", actor=actor)
    if ret.resellable:
        stock.move(entity=ret.entity, product=ret.product, quantity=ret.quantity, kind="return", actor=actor)
    ret.save()
    emit("wholesale.return_processed", ret)
    return ret
