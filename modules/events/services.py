"""Module 59 Événementiel.

RG01 tickets are sold only for a published event, inside the type's sale window; RG02 tickets sold ≤ type
quota and ≤ event capacity overall; RG03 each ticket has a unique random code; check-in once, only on the
event's entity, a void or used ticket is refused; RG04 cancelling an event voids tickets and credits the
paid invoices; RG05 rentals: Σ quantities of overlapping rentals ≤ quantity owned; price = qty × days × price;
RG06 event P&L = ticket revenue − confirmed vendor costs.
"""
from __future__ import annotations

import secrets

from django.db import transaction
from django.utils import timezone

from modules.sales import services as sales
from omni.sector import ZERO, RuleError, emit, transition

from .models import Event, EventVendor, Rental, RentalItem, Ticket, TicketType

E = Event.State


def publish(ev: Event, *, actor=None) -> Event:
    if not ev.ticket_types.exists():
        raise RuleError("RG01", "Créez au moins un type de billet.")
    transition(ev, E.PUBLISHED, allowed={E.DRAFT}, action="publish")
    ev.save(update_fields=["state", "updated_at"])
    emit("show_event.published", ev)
    return ev


@transaction.atomic
def sell_tickets(*, ticket_type: TicketType, quantity: int = 1, buyer=None, actor=None) -> list[Ticket]:
    tt = TicketType.objects.select_for_update().get(pk=ticket_type.pk)
    ev, now = tt.event, timezone.now()
    if ev.state != E.PUBLISHED or (tt.sale_start and now < tt.sale_start) or (tt.sale_end and now > tt.sale_end):
        raise RuleError("RG01", "La billetterie est fermée.")
    sold_type = tt.tickets.exclude(state="void").count()
    sold_event = Ticket.objects.filter(ticket_type__event=ev).exclude(state="void").count()
    if sold_type + quantity > tt.quota or sold_event + quantity > ev.capacity:
        raise RuleError("RG02", "Plus assez de places disponibles.", "quantity")
    inv = sales.create_invoice(entity=ev.entity, customer=buyer, origin=f"event:{ev.pk}", actor=actor,
                               lines=[{"label": f"{ev.name} — {tt.name}", "quantity": quantity,
                                       "unit_price": tt.price}]) if tt.price else None
    tickets = [Ticket.objects.create(entity=ev.entity, ticket_type=tt, holder=buyer, invoice=inv,
                                     code=secrets.token_hex(8).upper(), created_by=actor) for _ in range(quantity)]
    emit("show_event.ticket_sold", ev, quantity=quantity)
    return tickets


@transaction.atomic
def check_in(*, entity, code: str, actor=None) -> Ticket:
    t = Ticket.objects.select_for_update().filter(entity=entity, code=code.strip().upper()).first()
    if t is None:
        raise RuleError("RG03", "Billet inconnu.")
    if t.state != "valid":
        raise RuleError("RG03", "Billet déjà utilisé ou annulé.")
    t.state, t.checked_in_at = "used", timezone.now()
    t.save(update_fields=["state", "checked_in_at", "updated_at"])
    emit("show_event.checked_in", t.ticket_type.event, ticket=t.code)
    return t


@transaction.atomic
def cancel_event(ev: Event, *, actor=None) -> Event:
    transition(ev, E.CANCELLED, allowed={E.DRAFT, E.PUBLISHED}, action="cancel")
    invoices = set()
    for t in Ticket.objects.filter(ticket_type__event=ev, state="valid"):
        t.state = "void"
        t.save(update_fields=["state", "updated_at"])
        if t.invoice_id:
            invoices.add(t.invoice)
    for inv in invoices:
        sales.credit_note(inv, reason=f"Annulation : {ev.name}", actor=actor)
    ev.save()
    return ev


def item_available(item: RentalItem, start, end, exclude=None) -> int:
    qs = Rental.objects.filter(item=item, state__in=["booked", "out"], start_date__lte=end, end_date__gte=start)
    if exclude is not None:
        qs = qs.exclude(pk=exclude.pk)
    return item.quantity_owned - sum(r.quantity for r in qs)


@transaction.atomic
def rent(*, item: RentalItem, customer, quantity: int, start_date, end_date, event=None, actor=None) -> Rental:
    RentalItem.objects.select_for_update().get(pk=item.pk)
    if end_date < start_date:
        raise RuleError("RG05", "Période invalide.")
    if quantity > item_available(item, start_date, end_date):
        raise RuleError("RG05", f"{item_available(item, start_date, end_date)} disponible(s).", "quantity")
    r = Rental.objects.create(entity=item.entity, item=item, customer=customer, event=event, quantity=quantity,
                              start_date=start_date, end_date=end_date, created_by=actor)
    days = (end_date - start_date).days + 1
    sales.create_invoice(entity=item.entity, customer=customer, origin=f"rental:{r.pk}", actor=actor,
                         lines=[{"label": f"Location {item.name} — {days} j", "quantity": quantity * days,
                                 "unit_price": item.price_per_day}])
    return r


def profit_and_loss(ev: Event) -> dict:
    revenue = sum((t.ticket_type.price for t in Ticket.objects.filter(ticket_type__event=ev).exclude(state="void")
                   .select_related("ticket_type")), ZERO)
    costs = sum((v.cost for v in EventVendor.objects.filter(event=ev, confirmed=True)), ZERO)
    return {"revenue": str(revenue), "costs": str(costs), "result": str(revenue - costs),
            "tickets": Ticket.objects.filter(ticket_type__event=ev).exclude(state="void").count(),
            "checked_in": Ticket.objects.filter(ticket_type__event=ev, state="used").count()}
