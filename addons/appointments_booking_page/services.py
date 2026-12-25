"""Online booking: service → provider → day → free slot; the slot is booked at once and confirmed when paid."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.utils import timezone

NAME = "appointments_booking_page"
OFFER = "rendez-vous"
FIELDS = (
    {"name": "provider", "label": "Avec qui ?", "type": "select", "required": True, "source": "options"},
    {"name": "day", "label": "Jour", "type": "date", "required": True},
    {"name": "slot", "label": "Heure", "type": "select", "required": True, "source": "options",
     "depends": ["provider", "day"]},
    {"name": "notes", "label": "Précisions (facultatif)", "type": "text"},
)


def _services(entity_id: int):
    from modules.appointments.models import BookableService
    return BookableService.objects.filter(entity_id=entity_id, is_active=True, providers__is_active=True).distinct()


def _item(s) -> dict:
    return {"id": str(s.pk), "title": s.name, "subtitle": f"{s.duration_minutes} min", "date": None,
            "price": str(s.price), "left": None}


def items(entity_id: int, params: dict) -> list[dict]:
    return [_item(s) for s in _services(entity_id).order_by("name")]


def item(entity_id: int, item_id: str):
    s = _services(entity_id).filter(pk=item_id).first() if str(item_id).isdigit() else None
    return _item(s) if s else None


def _provider(entity_id: int, service, provider_id):
    p = service.providers.filter(is_active=True, pk=provider_id).first() if str(provider_id).isdigit() else None
    if p is None:
        raise ValidationError({"provider": ["Choisissez avec qui."]})
    return p


def _slots(entity_id: int, service, provider, day: str) -> list[dt.datetime]:
    from modules.appointments import services as appt
    try:
        d = dt.date.fromisoformat(day)
    except (TypeError, ValueError):
        return []
    if d < timezone.localdate() or d > timezone.localdate() + dt.timedelta(days=90):
        return []
    return appt.free_slots(provider=provider, service=service, day=d)


def options(entity_id: int, item_id: str, field: str, params: dict) -> list[dict]:
    service = _services(entity_id).get(pk=item_id)
    if field == "provider":
        return [{"value": str(p.pk), "label": p.name} for p in service.providers.filter(is_active=True)]
    if field == "slot":
        try:
            provider = _provider(entity_id, service, params.get("provider"))
        except ValidationError:
            return []
        return [{"value": t.isoformat(), "label": timezone.localtime(t).strftime("%H:%M")}
                for t in _slots(entity_id, service, provider, params.get("day", ""))]
    return []


def price(entity_id: int, item_id: str, quantity: int, data: dict) -> Decimal:
    service = _services(entity_id).get(pk=item_id)
    provider = _provider(entity_id, service, data.get("provider"))
    if data.get("slot") not in {t.isoformat() for t in _slots(entity_id, service, provider, data.get("day", ""))}:
        raise ValidationError({"slot": ["Ce créneau n'est plus libre : choisissez-en un autre."]})
    return service.price


def hold(order, robot) -> list:
    from modules.appointments import services as appt
    from modules.appointments.models import BookableService, Provider
    from omni.sector import RuleError
    service = BookableService.objects.get(pk=order.item_ref, entity_id=order.entity_id)
    provider = Provider.objects.get(pk=order.data["provider"], entity_id=order.entity_id)
    try:
        a = appt.book(provider=provider, service=service, contact=order.contact, actor=robot,
                      start=dt.datetime.fromisoformat(order.data["slot"]), notes=order.data.get("notes", ""))
    except RuleError as e:
        raise ValidationError({"slot": e.messages}) from e
    return [a.pk]


def _appointment(order):
    from modules.appointments.models import Appointment
    return Appointment.objects.filter(pk__in=order.held, entity_id=order.entity_id).first()


def release(order, robot) -> None:
    from modules.appointments import services as appt
    a = _appointment(order)
    if a and a.state == "booked":
        appt.cancel(a, reason="Non payé en ligne", actor=robot)


def fulfil(order, robot) -> list[dict]:
    from modules.appointments import services as appt
    a = _appointment(order)
    if a is None or a.state == "cancelled":
        raise ValidationError("Le créneau a été libéré : un nouveau rendez-vous est à prendre, le paiement est à "
                              "rembourser.")
    if a.state == "booked":
        appt.confirm(a, actor=robot)
    when = f"{timezone.localtime(a.start):%d/%m/%Y} à {timezone.localtime(a.start):%H:%M}"
    return [{"kind": "omni_appointments.appointment", "id": str(a.pk),
             "label": f"Rendez-vous {a.service.name} avec {a.provider.name}, le {when}"}]


def register() -> None:
    from addons.portal.shop import OFFERS, Offer
    OFFERS[OFFER] = Offer(id=OFFER, module=NAME, title="Prendre rendez-vous", items=items, item=item, price=price,
                          fields=FIELDS, options=options, hold=hold, release=release, fulfil=fulfil, max_quantity=1)
