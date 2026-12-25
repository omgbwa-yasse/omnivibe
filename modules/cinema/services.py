"""Module 111 Cinéma / salle de spectacle.

RG01 end = start + duration; screenings in one hall never overlap, cleaning time P01 included;
RG02 a seat exists in the hall map (row letter + number) and is not disabled; RG03 a seat is sold once per
screening (database constraint); premium rows use the premium price; RG04 sales and concessions are paid
at the till (20); RG05 a cancelled or past screening sells nothing; fill rate = seats sold / usable seats.
"""
from __future__ import annotations

import datetime as dt
import string

from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.pos import services as pos
from omni.core.settings import get_setting
from omni.sector import RuleError, emit

from .models import Hall, Screening, SeatTicket, Show


def seat_map(hall: Hall) -> list[str]:
    return [f"{string.ascii_uppercase[r]}{n}" for r in range(hall.rows) for n in range(1, hall.seats_per_row + 1)
            if f"{string.ascii_uppercase[r]}{n}" not in hall.disabled_seats]


@transaction.atomic
def schedule(*, show: Show, hall: Hall, start: dt.datetime, price, premium_price=None, language: str = "",
             actor=None) -> Screening:
    Hall.objects.select_for_update().get(pk=hall.pk)
    end = start + dt.timedelta(minutes=show.duration_minutes)
    gap = dt.timedelta(minutes=int(get_setting("cinema", "screening.cleaning_minutes", entity=hall.entity)))
    if Screening.objects.filter(hall=hall, cancelled=False, start__lt=end + gap, end__gt=start - gap).exists():
        raise RuleError("RG01", "La salle est occupée sur ce créneau (nettoyage compris).", "start")
    sc = Screening.objects.create(entity=hall.entity, show=show, hall=hall, start=start, end=end, price=price,
                                  premium_price=premium_price if premium_price is not None else price,
                                  language=language, created_by=actor)
    emit("cinema.screening_scheduled", sc)
    return sc


def free_seats(sc: Screening) -> list[str]:
    taken = set(sc.seats.filter(state="sold").values_list("seat", flat=True))
    return [s for s in seat_map(sc.hall) if s not in taken]


@transaction.atomic
def sell_seats(sc: Screening, *, seats: list[str], session, payments: list[dict], customer=None,
               concessions: list[dict] = (), actor=None) -> list[SeatTicket]:
    if sc.cancelled or sc.start < timezone.now():
        raise RuleError("RG05", "Séance annulée ou commencée.")
    valid = set(seat_map(sc.hall))
    bad = [s for s in seats if s not in valid]
    if bad:
        raise RuleError("RG02", f"Places inexistantes : {', '.join(bad)}.", "seats")
    tickets = []
    try:
        with transaction.atomic():
            for seat in seats:
                price = sc.premium_price if seat[0] in sc.hall.premium_rows else sc.price
                tickets.append(SeatTicket.objects.create(entity=sc.entity, screening=sc, seat=seat, price=price,
                                                         customer=customer, created_by=actor))
    except IntegrityError:
        raise RuleError("RG03", "Une des places vient d'être vendue.", "seats") from None
    lines = [{"label": f"{sc.show.title} {sc.start:%d/%m %H:%M} — place {t.seat}", "unit_price": t.price}
             for t in tickets] + list(concessions)
    order = pos.checkout(session, lines=lines, payments=payments, customer=customer, origin=f"cinema:{sc.pk}",
                         actor=actor)
    SeatTicket.objects.filter(pk__in=[t.pk for t in tickets]).update(pos_order=order)
    emit("cinema.seats_sold", sc, seats=seats)
    return tickets


def fill_rate(sc: Screening) -> int:
    usable = len(seat_map(sc.hall))
    return int(sc.seats.filter(state="sold").count() * 100 / usable) if usable else 0
