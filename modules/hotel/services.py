"""Module 46 Hôtel.

RG01 departure > arrival; guests ≤ room type capacity; RG02 a room type is bookable while its confirmed or
in-house reservations overlapping the stay stay below its number of rooms; RG03 check-in only on/after the
arrival date, assigns a clean, unoccupied room of the type (or the chosen one); RG04 folio charges only
while in house; RG05 check-out invoices nights × rate + tourist tax (P02 × nights × adults) + charges,
frees the room, marks it dirty and creates a departure housekeeping task; RG06 cleaning a room sets it clean.
"""
from __future__ import annotations

import datetime as dt

from django.db import transaction
from django.utils import timezone

from modules.sales import services as sales
from omni.core.settings import get_setting
from omni.sector import D, RuleError, assign_number, emit, transition

from .models import FolioCharge, HousekeepingTask, Reservation, Room, RoomType

R = Reservation.State
ACTIVE = (R.CONFIRMED, R.CHECKED_IN)


def free_rooms_count(room_type: RoomType, arrival: dt.date, departure: dt.date, exclude=None) -> int:
    qs = Reservation.objects.filter(room_type=room_type, state__in=ACTIVE, arrival__lt=departure,
                                    departure__gt=arrival)
    if exclude is not None:
        qs = qs.exclude(pk=exclude.pk)
    return room_type.rooms.exclude(housekeeping="maintenance").count() - qs.count()


@transaction.atomic
def reserve(*, guest, room_type: RoomType, arrival: dt.date, departure: dt.date, adults: int = 1,
            children: int = 0, channel: str = "direct", actor=None) -> Reservation:
    if departure <= arrival:
        raise RuleError("RG01", "La date de départ doit suivre l'arrivée.", "departure")
    if adults + children > room_type.capacity:
        raise RuleError("RG01", f"Capacité du type de chambre : {room_type.capacity}.")
    RoomType.objects.select_for_update().get(pk=room_type.pk)
    if free_rooms_count(room_type, arrival, departure) <= 0:
        raise RuleError("RG02", "Plus de chambre disponible pour ces dates.")
    res = Reservation(entity=room_type.entity, guest=guest, room_type=room_type, arrival=arrival,
                      departure=departure, adults=adults, children=children, channel=channel,
                      rate=room_type.nightly_rate, created_by=actor)
    assign_number(res, name="hotel.reservation",
                  pattern=get_setting("hotel", "numbering.reservation_pattern", entity=room_type.entity))
    res.save()
    emit("hotel.reserved", res)
    return res


@transaction.atomic
def check_in(res: Reservation, *, room_id: int | None = None, actor=None, today: dt.date | None = None):
    today = today or timezone.localdate()
    if today < res.arrival:
        raise RuleError("RG03", "Arrivée prévue le " + res.arrival.isoformat())
    rooms = Room.objects.select_for_update().filter(room_type=res.room_type, housekeeping="clean", occupied=False)
    room = rooms.filter(pk=room_id).first() if room_id else rooms.order_by("number").first()
    if room is None:
        raise RuleError("RG03", "Aucune chambre propre et libre de ce type.")
    transition(res, R.CHECKED_IN, allowed={R.CONFIRMED}, action="check_in")
    res.room = room
    room.occupied = True
    room.save(update_fields=["occupied", "updated_at"])
    res.save()
    emit("hotel.checked_in", res, room=room.number)
    return res


def add_charge(res: Reservation, *, label: str, amount, actor=None) -> FolioCharge:
    if res.state != R.CHECKED_IN:
        raise RuleError("RG04", "Le client n'est pas en séjour.")
    return FolioCharge.objects.create(entity=res.entity, reservation=res, date=timezone.localdate(), label=label,
                                      amount=D(amount), created_by=actor)


@transaction.atomic
def check_out(res: Reservation, *, actor=None) -> Reservation:
    transition(res, R.CHECKED_OUT, allowed={R.CHECKED_IN}, action="check_out")
    nights = (res.departure - res.arrival).days
    lines = [{"label": f"Hébergement ch. {res.room.number} — {nights} nuit(s)", "quantity": nights,
              "unit_price": res.rate}]
    tax = D(get_setting("hotel", "stay.tourist_tax_per_night", entity=res.entity))
    if tax:
        lines.append({"label": "Taxe de séjour", "quantity": nights * res.adults, "unit_price": tax})
    lines += [{"label": c.label, "unit_price": c.amount} for c in res.charges.all()]
    res.invoice = sales.create_invoice(entity=res.entity, customer=res.guest, lines=lines,
                                       origin=f"hotel:{res.number}", actor=actor)
    room = res.room
    room.occupied, room.housekeeping = False, "dirty"
    room.save(update_fields=["occupied", "housekeeping", "updated_at"])
    HousekeepingTask.objects.create(entity=res.entity, room=room, date=timezone.localdate())
    res.save()
    emit("hotel.checked_out", res, total=str(res.invoice.total))
    return res


@transaction.atomic
def cancel(res: Reservation, *, actor=None) -> Reservation:
    transition(res, R.CANCELLED, allowed={R.CONFIRMED}, action="cancel")
    res.save()
    emit("hotel.cancelled", res)
    return res


@transaction.atomic
def mark_clean(task: HousekeepingTask, *, actor=None) -> HousekeepingTask:
    task.done = True
    task.save(update_fields=["done", "updated_at"])
    Room.objects.filter(pk=task.room_id).update(housekeeping="clean")
    return task


def occupancy(entity, day: dt.date) -> dict:
    rooms = Room.objects.filter(entity=entity).exclude(housekeeping="maintenance").count()
    sold = Reservation.objects.filter(entity=entity, state__in=ACTIVE + (R.CHECKED_OUT,), arrival__lte=day,
                                      departure__gt=day).count()
    return {"rooms": rooms, "sold": sold, "rate": int(sold * 100 / rooms) if rooms else 0}
