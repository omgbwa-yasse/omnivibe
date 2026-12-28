"""Online workshop appointments (portal).

RG01 — the customer chooses one of their vehicles (garage vehicles whose owner is the signed-in contact), a day
       and a free slot; the appointment is a native booking of module garage, checked by its own rule (RG19).
RG02 — slots: opening hours P01 (08:00-17:00), length P02 minutes (60), from tomorrow up to P03 days (30), no
       Sunday; a slot is free while fewer bookings than P04 (number of active bays, or 2) overlap it.
RG03 — the portal lists the customer's coming appointments; the day before, the task garage_appointments_remind
       raises garage_appointments.reminder (module notifications sends it by e-mail or SMS).
"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.utils import timezone

from omni.core import audit
from omni.core.activation import is_enabled
from omni.core.settings import get_setting
from omni.sector import emit

from .models import OnlineBooking

FORM = "garage_appointment"
KIND = "omni_garage.booking"


def _s(entity_id, key, default):
    try:
        v = get_setting("garage_appointments", key, entity=entity_id)
        return default if v in (None, "") else v
    except Exception:  # noqa: BLE001
        return default


def _vehicles(contact):
    from modules.garage.models import Vehicle
    return Vehicle.objects.filter(entity_id=contact.entity_id, customer=contact)


def _capacity(entity_id) -> int:
    from modules.garage.models import Bay
    n = int(_s(entity_id, "capacity", 0) or 0)
    return n or Bay.objects.filter(entity_id=entity_id, archived_at__isnull=True).count() or 2


def slots(entity_id: int, day: dt.date) -> list[dt.datetime]:
    from modules.garage.models import Booking
    today = timezone.localdate()
    if day <= today or day > today + dt.timedelta(days=int(_s(entity_id, "max_days", 30))) or day.weekday() == 6:
        return []
    start_s, end_s = str(_s(entity_id, "hours", "08:00-17:00")).split("-")
    tz = timezone.get_current_timezone()
    t = dt.datetime.combine(day, dt.time.fromisoformat(start_s.strip()), tzinfo=tz)
    end = dt.datetime.combine(day, dt.time.fromisoformat(end_s.strip()), tzinfo=tz)
    step = dt.timedelta(minutes=int(_s(entity_id, "slot_minutes", 60)))
    booked = [(b.start, b.start + dt.timedelta(hours=float(b.hours))) for b in
              Booking.objects.filter(entity_id=entity_id, status="booked", start__date=day)]
    cap, out = _capacity(entity_id), []
    while t + step <= end:
        if sum(1 for s, e in booked if s < t + step and t < e) < cap:
            out.append(t)
        t += step
    return out


def _choices(contact) -> dict:
    today = timezone.localdate()
    opts = []
    for i in range(1, 15):
        d = today + dt.timedelta(days=i)
        for t in slots(contact.entity_id, d):
            opts.append({"value": t.isoformat(), "label": timezone.localtime(t).strftime("%a %d/%m à %H:%M")})
    return {"vehicle": [{"value": str(v.pk), "label": f"{v.plate} {getattr(v, 'make', '')}".strip()}
                        for v in _vehicles(contact)], "slot": opts[:120]}


def book(contact, data: dict):
    from modules.garage import services as garage
    from modules.garage.models import Booking
    v = _vehicles(contact).filter(pk=data.get("vehicle")).first()
    if v is None:
        raise ValidationError({"vehicle": ["Choisissez un de vos véhicules."]})
    try:
        start = dt.datetime.fromisoformat(str(data.get("slot")))
    except ValueError as e:
        raise ValidationError({"slot": ["Choisissez un créneau."]}) from e
    if start not in slots(contact.entity_id, timezone.localtime(start).date()):
        raise ValidationError({"slot": ["Ce créneau vient d'être pris : choisissez-en un autre."]})
    hours = Decimal(int(_s(contact.entity_id, "slot_minutes", 60))) / 60
    b = Booking(entity_id=contact.entity_id, vehicle=v, start=start, hours=hours,
                request=(data.get("request") or "Rendez-vous pris en ligne")[:2000])
    garage.validate_booking(b)
    b.save()
    OnlineBooking.objects.create(entity_id=b.entity_id, booking=b, contact=contact)
    audit.log(actor=None, action="portal.garage_booking", obj=b, entity_id=b.entity_id, data={"contact": str(contact.pk)})
    emit("garage_appointments.booked", b, plate=v.plate, start=start.isoformat())
    return b


def _submit(contact, data: dict) -> str:
    b = book(contact, data)
    return f"Rendez-vous enregistré le {timezone.localtime(b.start):%d/%m/%Y à %H:%M}."


def section(contact) -> list[dict]:
    from modules.garage.models import Booking
    if not is_enabled("garage_appointments", contact.entity_id) or not _vehicles(contact).exists():
        return []
    rows = [{"id": str(b.pk), "title": f"{b.vehicle.plate} — {b.request[:80]}", "ref": "",
             "status": b.get_status_display(), "date": timezone.localtime(b.start).isoformat(), "amount": None,
             "files": []} for b in Booking.objects.filter(vehicle__in=_vehicles(contact),
                                                         start__gte=timezone.now()).order_by("start")[:20]]
    return [{"module": "garage", "kind": KIND, "title": "Mes rendez-vous atelier", "rows": rows, "forms": [FORM]}]


def remind(today=None) -> int:
    today = today or timezone.localdate()
    n = 0
    for ob in OnlineBooking.objects.filter(reminded_at__isnull=True, booking__status="booked",
                                           booking__start__date=today + dt.timedelta(days=1)).select_related(
            "booking__vehicle", "contact"):
        b, c = ob.booking, ob.contact
        emit("garage_appointments.reminder", ob, email=c.email, phone=c.phone, name=c.name, plate=b.vehicle.plate,
             title=f"Rappel : rendez-vous atelier demain à {timezone.localtime(b.start):%H:%M}")
        ob.reminded_at = timezone.now()
        ob.save(update_fields=["reminded_at"])
        n += 1
    return n


def register() -> None:
    from addons.portal import services as portal
    from addons.portal.forms import FORMS, PortalForm
    FORMS[FORM] = PortalForm(
        id=FORM, title="Prendre rendez-vous à l'atelier", choices=_choices, submit=_submit,
        available=lambda c: is_enabled("garage_appointments", c.entity_id) and _vehicles(c).exists(),
        fields=[{"name": "vehicle", "label": "Véhicule", "type": "select", "required": True},
                {"name": "slot", "label": "Créneau", "type": "select", "required": True},
                {"name": "request", "label": "Votre demande (entretien, bruit, voyant…)", "type": "textarea"}])
    if section not in portal.SECTIONS:
        portal.SECTIONS.append(section)
    portal.HIDDEN_KINDS.add(KIND)
