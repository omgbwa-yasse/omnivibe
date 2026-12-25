"""Module 60 Agence de voyage.

RG01 a file built from a package copies its components (price × travellers); RG02 margin = price − cost per
booking; confirmation refused if one booking's margin is below P02 % (unless forced); RG03 confirming
invoices the customer (17) and orders each supplier (18, one purchase order per supplier); RG04 flights need
a PNR before confirmation; RG05 cancellation credits the invoice and cancels unreceived supplier orders.
"""
from __future__ import annotations

from django.db import transaction

from modules.purchases import services as purchases
from modules.sales import services as sales
from omni.core.settings import get_setting
from omni.sector import ZERO, D, RuleError, assign_number, emit, transition

from .models import TravelBooking, TravelFile

F = TravelFile.State


@transaction.atomic
def open_file(*, customer, destination: str, departure_date, return_date=None, travellers=(), package=None,
              actor=None) -> TravelFile:
    f = TravelFile(entity=customer.entity, customer=customer, destination=destination,
                   departure_date=departure_date, return_date=return_date, package=package, created_by=actor)
    assign_number(f, name="travel.file", pattern=get_setting("travel_agency", "numbering.file_pattern",
                                                             entity=customer.entity))
    f.save()
    f.travellers.set(list(travellers) or [customer])
    if package:
        n = f.travellers.count()
        for c in package.components:
            TravelBooking.objects.create(entity=f.entity, file=f, kind=c.get("kind", "other"), label=c["label"],
                                         cost=D(c.get("cost", 0)) * n, price=D(c.get("price", 0)) * n)
    return f


def totals(f: TravelFile) -> dict:
    cost = sum((b.cost for b in f.bookings.all()), ZERO)
    price = sum((b.price for b in f.bookings.all()), ZERO)
    return {"cost": cost, "price": price, "margin": price - cost,
            "margin_percent": int((price - cost) * 100 / price) if price else 0}


@transaction.atomic
def confirm(f: TravelFile, *, force: bool = False, actor=None) -> TravelFile:
    bookings = list(f.bookings.select_related("supplier"))
    if not bookings:
        raise RuleError("RG03", "Dossier sans prestation.")
    if any(b.kind == "flight" and not b.reference for b in bookings):
        raise RuleError("RG04", "Renseignez le PNR des vols.")
    floor = D(get_setting("travel_agency", "margin.min_percent", entity=f.entity))
    low = [b.label for b in bookings if b.price and (b.price - b.cost) * 100 / b.price < floor]
    if low and not force:
        raise RuleError("RG02", f"Marge inférieure à {floor} % : {', '.join(low)}.")
    transition(f, F.CONFIRMED, allowed={F.QUOTE}, action="confirm")
    f.invoice = sales.create_invoice(entity=f.entity, customer=f.customer, origin=f"travel:{f.number}", actor=actor,
                                     lines=[{"label": f"{b.get_kind_display()} — {b.label}", "unit_price": b.price}
                                            for b in bookings])
    by_supplier: dict = {}
    for b in bookings:
        if b.supplier_id:
            by_supplier.setdefault(b.supplier, []).append(b)
    for supplier, items in by_supplier.items():
        po = purchases.create_order(entity=f.entity, supplier=supplier, origin=f"travel:{f.number}", confirm=True,
                                    actor=actor, lines=[{"label": f"{b.label} ({b.reference})",
                                                         "unit_price": b.cost} for b in items])
        TravelBooking.objects.filter(pk__in=[b.pk for b in items]).update(purchase_order=po)
    f.save()
    emit("travel.file_confirmed", f, margin=str(totals(f)["margin"]))
    return f


@transaction.atomic
def cancel(f: TravelFile, *, reason: str = "", actor=None) -> TravelFile:
    transition(f, F.CANCELLED, allowed={F.QUOTE, F.CONFIRMED}, action="cancel")
    if f.invoice and f.invoice.state != "cancelled":
        sales.credit_note(f.invoice, reason=reason or "Annulation du dossier", actor=actor)
    for b in f.bookings.exclude(purchase_order=None).select_related("purchase_order"):
        if b.purchase_order.state == "confirmed":
            purchases.cancel_order(b.purchase_order, actor=actor)
    f.save()
    emit("travel.file_cancelled", f)
    return f
