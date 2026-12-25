"""Online bus tickets: departure → boarding and alighting stops → seat held while paying → ticket issued."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.utils import timezone

from omni.core.settings import get_setting

NAME = "passenger_online_tickets"
OFFER = "voyages"
M = "passenger_transport"
FIELDS = (
    {"name": "origin", "label": "Départ de", "type": "select", "required": True, "source": "options"},
    {"name": "destination", "label": "Arrivée à", "type": "select", "required": True, "source": "options"},
    {"name": "passenger_name", "label": "Nom du voyageur (si ce n'est pas vous)", "type": "text"},
    {"name": "id_document", "label": "N° de pièce d'identité", "type": "text"},
)


def _trips(entity_id: int):
    from modules.passenger_transport.models import Trip
    now = timezone.now()
    days = int(get_setting(NAME, "days_ahead", entity=entity_id))
    close = int(get_setting(M, "sales.close_minutes", entity=entity_id))
    return (Trip.objects.filter(entity_id=entity_id, status="scheduled", line__is_active=True,
                                departure__gt=now + dt.timedelta(minutes=close),
                                departure__lte=now + dt.timedelta(days=days)).select_related("line", "bus"))


def _ends(trip):
    stops = list(trip.line.stops.order_by("order").select_related("station"))
    return stops


def _item(trip) -> dict:
    from modules.passenger_transport import services as pt
    stops = _ends(trip)
    left = len(pt.free_seats(trip, stops[0].station_id, stops[-1].station_id)) if len(stops) > 1 else 0
    when = f"{timezone.localtime(trip.departure):%d/%m} à {timezone.localtime(trip.departure):%H:%M}"
    return {"id": str(trip.pk), "title": f"{trip.line.name} — départ {when}",
            "subtitle": " → ".join(s.station.name for s in stops), "date": trip.departure.isoformat(),
            "when": "", "price": None, "left": left}


def items(entity_id: int, params: dict) -> list[dict]:
    return [_item(t) for t in _trips(entity_id).order_by("departure")[:100]]


def item(entity_id: int, item_id: str):
    t = _trips(entity_id).filter(pk=item_id).first() if str(item_id).isdigit() else None
    return _item(t) if t else None


def options(entity_id: int, item_id: str, field: str, params: dict) -> list[dict]:
    trip = _trips(entity_id).get(pk=item_id)
    stops = _ends(trip)
    if field == "origin":
        return [{"value": str(s.station_id), "label": s.station.name} for s in stops[:-1]]
    if field == "destination":
        first = next((s.order for s in stops if str(s.station_id) == str(params.get("origin"))), None)
        return [{"value": str(s.station_id), "label": s.station.name} for s in stops
                if first is not None and s.order > first]
    return []


def price(entity_id: int, item_id: str, quantity: int, data: dict) -> Decimal:
    from modules.passenger_transport import services as pt
    from omni.vertical import BusinessRuleError as RuleError
    trip = _trips(entity_id).get(pk=item_id)
    if get_setting(M, "passenger.id_required", entity=entity_id) and not data.get("id_document"):
        raise ValidationError({"id_document": ["La pièce d'identité du voyageur est obligatoire."]})
    try:
        if not pt.free_seats(trip, data.get("origin"), data.get("destination")):
            raise ValidationError({"item": ["Le car est complet sur ce trajet."]})
        return pt.fare(trip, data.get("origin"), data.get("destination"))
    except RuleError as e:
        raise ValidationError({"destination": e.messages}) from e


def _passenger(order) -> str:
    return order.data.get("passenger_name") or order.contact.name


def hold(order, robot) -> list:
    from modules.passenger_transport import services as pt
    from modules.passenger_transport.models import Trip
    trip = Trip.objects.get(pk=order.item_ref, entity_id=order.entity_id)
    h = pt.hold_seat(trip, robot, {"origin_id": order.data["origin"], "destination_id": order.data["destination"],
                                   "passenger_name": _passenger(order), "passenger_phone": order.contact.phone})
    return [h.pk]


def release(order, robot) -> None:
    from modules.passenger_transport.models import SeatHold
    SeatHold.objects.filter(pk__in=order.held, status="held").update(status="released",
                                                                     status_reason="Non payé en ligne")


def fulfil(order, robot) -> list[dict]:
    from modules.passenger_transport import services as pt
    from modules.passenger_transport.models import SeatHold, Ticket, Trip
    from omni.vertical import BusinessRuleError as RuleError
    h = SeatHold.objects.filter(pk__in=order.held).first()
    data = {"id_document": order.data.get("id_document", ""), "method": "mobile_money"}
    try:
        if h is not None and h.status == "held" and h.expires_at > timezone.now():
            t = pt.sell_hold(h, robot, data)
        else:                                       # hold gone: any free seat on the same journey
            t = pt.sell_ticket(trip=Trip.objects.get(pk=order.item_ref), origin_id=order.data["origin"],
                               destination_id=order.data["destination"], passenger_name=_passenger(order),
                               passenger_phone=order.contact.phone, actor=robot, method="mobile_money",
                               id_document=order.data.get("id_document", ""))
    except RuleError as e:
        raise ValidationError(" ".join(e.messages)) from e
    Ticket.objects.filter(pk=t.pk).update(channel="online")
    when = f"{timezone.localtime(t.trip.departure):%d/%m} à {timezone.localtime(t.trip.departure):%H:%M}"
    return [{"kind": "omni_passenger_transport.ticket", "id": str(t.pk),
             "label": f"Billet {t.number} — siège {t.seat} — {t.origin.name} → {t.destination.name}, départ le {when}"}]


def register() -> None:
    from addons.portal.shop import OFFERS, Offer
    OFFERS[OFFER] = Offer(id=OFFER, module=NAME, title="Billets de car", items=items, item=item, price=price,
                          fields=FIELDS, options=options, hold=hold, release=release, fulfil=fulfil, max_quantity=1,
                          perms=(f"{M}.sell_ticket", "sales.operate", "sales.manage"))
