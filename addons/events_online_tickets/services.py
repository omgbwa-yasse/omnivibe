"""Online ticketing: ticket types on sale, sold once the payment is confirmed (capacity checked again then)."""
from __future__ import annotations

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone

NAME = "events_online_tickets"
OFFER = "billetterie"


def _on_sale(entity_id: int):
    from modules.events.models import TicketType
    now = timezone.now()
    return (TicketType.objects.filter(entity_id=entity_id, event__state="published", event__end__gte=now)
            .filter(Q(sale_start__isnull=True) | Q(sale_start__lte=now))
            .filter(Q(sale_end__isnull=True) | Q(sale_end__gte=now)).select_related("event"))


def _left(tt) -> int:
    from modules.events.models import Ticket
    sold_type = tt.tickets.exclude(state="void").count()
    sold_event = Ticket.objects.filter(ticket_type__event=tt.event).exclude(state="void").count()
    return max(0, min(tt.quota - sold_type, tt.event.capacity - sold_event))


def _item(tt) -> dict:
    ev = tt.event
    return {"id": str(tt.pk), "title": f"{ev.name} — {tt.name}", "subtitle": ev.venue,
            "date": ev.start.isoformat(), "price": str(tt.price), "left": _left(tt)}


def items(entity_id: int, params: dict) -> list[dict]:
    return [_item(tt) for tt in _on_sale(entity_id).order_by("event__start", "price")]


def item(entity_id: int, item_id: str):
    tt = _on_sale(entity_id).filter(pk=item_id).first() if str(item_id).isdigit() else None
    return _item(tt) if tt else None


def price(entity_id: int, item_id: str, quantity: int, data: dict) -> Decimal:
    tt = _on_sale(entity_id).get(pk=item_id)
    if _left(tt) < quantity:
        raise ValidationError({"quantity": [f"Il reste {_left(tt)} place(s)."]})
    return tt.price * quantity


def fulfil(order, robot) -> list[dict]:
    from modules.events import services as events
    from modules.events.models import TicketType
    from modules.sales import services as sales
    from omni.sector import RuleError
    tt = TicketType.objects.get(pk=order.item_ref, entity_id=order.entity_id)
    try:
        tickets = events.sell_tickets(ticket_type=tt, quantity=order.quantity, buyer=order.contact, actor=robot)
    except RuleError as e:
        raise ValidationError(" ".join(e.messages)) from e
    inv = tickets[0].invoice
    if inv is not None and inv.balance > 0:
        sales.register_payment(inv, amount=inv.balance, method="mobile_money", reference=str(order.token)[:20],
                               actor=robot)
    return [{"kind": "omni_events.ticket", "id": str(t.pk), "label": f"Billet {t.code} — {order.title}"}
            for t in tickets]


def register() -> None:
    from addons.portal.shop import OFFERS, Offer
    OFFERS[OFFER] = Offer(id=OFFER, module=NAME, title="Billetterie", items=items, item=item, price=price,
                          fulfil=fulfil)
