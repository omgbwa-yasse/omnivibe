"""Module 94 Traiteur.

RG01 quote total = Σ guests × portions per guest × price + Σ equipment × rental price; RG02 equipment
booked for a date never exceeds the quantity owned (other accepted/delivered quotes the same day);
RG03 acceptance issues a 17 Ventes quote and a deposit invoice (deposit %); RG04 production sheet =
portions per dish; RG05 delivery invoices the balance; RG06 at return, missing equipment is invoiced at
replacement price and the event is closed.
"""
from __future__ import annotations

from django.db import transaction

from modules.sales import services as sales
from omni.sector import ZERO, RuleError, cents, emit, transition

from .models import Equipment, EquipmentBooking, EventQuote

Q = EventQuote.State
BUSY = (Q.ACCEPTED, Q.DELIVERED)


def compute_total(q: EventQuote) -> EventQuote:
    food = sum((cents(q.guests * ln.per_guest * ln.unit_price) for ln in q.menu.all()), ZERO)
    gear = sum((b.quantity * b.equipment.rental_price for b in q.equipment.select_related("equipment")), ZERO)
    q.total = food + gear
    q.save(update_fields=["total", "updated_at"])
    return q


def available(equipment: Equipment, day, exclude: EventQuote | None = None) -> int:
    qs = EquipmentBooking.objects.filter(equipment=equipment, quote__event_date=day, quote__state__in=BUSY)
    if exclude is not None:
        qs = qs.exclude(quote=exclude)
    return equipment.quantity_owned - sum(b.quantity - b.returned for b in qs)


@transaction.atomic
def accept(q: EventQuote, *, actor=None) -> EventQuote:
    for b in q.equipment.select_related("equipment"):
        Equipment.objects.select_for_update().get(pk=b.equipment_id)
        if b.quantity > available(b.equipment, q.event_date, exclude=q):
            raise RuleError("RG02", f"{b.equipment.name} : {available(b.equipment, q.event_date, q)} disponible(s).")
    compute_total(q)
    transition(q, Q.ACCEPTED, allowed={Q.DRAFT}, action="accept")
    lines = [{"product": ln.product, "quantity": q.guests * ln.per_guest, "unit_price": ln.unit_price}
             for ln in q.menu.select_related("product")]
    lines += [{"label": f"Location {b.equipment.name}", "quantity": b.quantity,
               "unit_price": b.equipment.rental_price} for b in q.equipment.select_related("equipment")]
    q.sales_quote = sales.create_document(entity=q.entity, kind="quote", customer=q.customer, lines=lines,
                                          origin=f"catering:{q.pk}", post=True, actor=actor)
    deposit = cents(q.total * q.deposit_percent / 100)
    if deposit:
        q.deposit_invoice = sales.create_invoice(entity=q.entity, customer=q.customer, origin=f"catering:{q.pk}",
                                                 actor=actor, lines=[{"label": f"Acompte — {q.event_name}",
                                                                      "unit_price": deposit}])
    q.save()
    emit("catering.quote_accepted", q, total=str(q.total))
    return q


def production_sheet(q: EventQuote) -> list[dict]:
    return [{"dish": ln.product.name, "portions": str(q.guests * ln.per_guest)}
            for ln in q.menu.select_related("product")]


@transaction.atomic
def deliver(q: EventQuote, *, actor=None) -> EventQuote:
    transition(q, Q.DELIVERED, allowed={Q.ACCEPTED}, action="deliver")
    balance = q.total - (q.deposit_invoice.total if q.deposit_invoice else ZERO)
    if balance > 0:
        sales.create_invoice(entity=q.entity, customer=q.customer, origin=f"catering:{q.pk}", actor=actor,
                             lines=[{"label": f"Solde — {q.event_name}", "unit_price": balance}])
    q.save()
    emit("catering.delivered", q)
    return q


@transaction.atomic
def return_equipment(q: EventQuote, *, returned: dict, actor=None) -> EventQuote:
    """`returned` = {booking_id: quantity back}; the missing units are invoiced (RG06)."""
    transition(q, Q.CLOSED, allowed={Q.DELIVERED}, action="close")
    missing = []
    for b in q.equipment.select_related("equipment"):
        back = int(returned.get(str(b.pk), returned.get(b.pk, b.quantity)))
        if not 0 <= back <= b.quantity:
            raise RuleError("RG06", f"Quantité retournée invalide pour {b.equipment.name}.")
        b.returned = back
        b.save(update_fields=["returned", "updated_at"])
        if back < b.quantity:
            missing.append({"label": f"Matériel manquant : {b.equipment.name}", "quantity": b.quantity - back,
                            "unit_price": b.equipment.replacement_price})
    if missing:
        sales.create_invoice(entity=q.entity, customer=q.customer, lines=missing, origin=f"catering:{q.pk}",
                             actor=actor)
    q.save()
    return q
