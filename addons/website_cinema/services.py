"""Online booking of cinema seats.

RG01 seats exist in the hall map and are free (rules RG02, RG03 of module Cinéma, through its seat map and its
unique « sold » constraint); RG02 at most P03 seats; RG03 the screening is neither cancelled nor started;
RG04 an unpaid booking is released after P02 minutes (tickets refunded, seats free again); RG05 a payment
confirmed by website_payments marks the booking paid; a paid booking is never released by the delay.
"""

from __future__ import annotations

import datetime as dt
import logging

from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.cinema import services as cin
from modules.cinema.models import Screening, SeatTicket
from omni.core.settings import get_setting
from omni.events import bus
from omni.sector import RuleError, assign_number, emit

from .models import WebSeatBooking as W

A = "website_cinema"
log = logging.getLogger(__name__)


def _p(key, entity_id):
    return get_setting(A, key, entity=entity_id)


@transaction.atomic
def book(*, site, screening: Screening, seats: list[str], customer) -> W:
    release_overdue(site.entity_id)
    sc = Screening.objects.select_for_update().get(pk=screening.pk)
    seats = sorted({s.strip().upper() for s in seats if s.strip()})
    if not seats:
        raise RuleError("RG01", "Choisissez au moins une place.", "seats")
    if len(seats) > int(_p("max_seats", site.entity_id)):
        raise RuleError("RG02", f"{_p('max_seats', site.entity_id)} places au plus par réservation.", "seats")
    if sc.cancelled or sc.start < timezone.now():
        raise RuleError("RG03", "Séance annulée ou commencée.")
    free = set(cin.free_seats(sc))
    taken = [s for s in seats if s not in free]
    if taken:
        raise RuleError("RG01", f"Places indisponibles : {', '.join(taken)}.", "seats")
    b = W(
        entity_id=site.entity_id,
        site=site,
        screening=sc,
        customer=customer,
        seats=seats,
        expires_at=timezone.now() + dt.timedelta(minutes=int(_p("hold_minutes", site.entity_id))),
    )
    assign_number(b, name="website_cinema.booking", pattern=_p("numbering.pattern", site.entity_id))
    tickets = []
    try:
        with transaction.atomic():
            for seat in seats:
                price = sc.premium_price if seat[0] in sc.hall.premium_rows else sc.price
                tickets.append(
                    SeatTicket.objects.create(
                        entity_id=sc.entity_id, screening=sc, seat=seat, price=price, customer=customer
                    )
                )
    except IntegrityError:
        raise RuleError("RG01", "Une des places vient d'être prise.", "seats") from None
    b.total = sum((t.price for t in tickets), start=0)
    b.save()
    b.tickets.set(tickets)
    emit("website_cinema.booked", b, seats=seats)
    return b


@transaction.atomic
def release(b: W, reason: str = "delay") -> W:
    if b.state != W.State.PENDING:
        raise RuleError("RG04", "Seule une réservation en attente de paiement peut être libérée.")
    b.tickets.update(state="refunded")
    b.state = W.State.RELEASED
    b.save(update_fields=["state", "updated_at"])
    emit("website_cinema.released", b, reason=reason)
    return b


def release_overdue(entity_id: int | None = None) -> int:
    """RG04 — called before each booking, on each render of the block and by the command."""
    qs = W.objects.filter(state=W.State.PENDING, expires_at__lt=timezone.now())
    if entity_id:
        qs = qs.filter(entity_id=entity_id)
    n = 0
    for b in qs:
        release(b)
        n += 1
    return n


def mark_paid(b: W) -> W:
    if b.state == W.State.PAID:
        return b
    if b.state == W.State.RELEASED:  # paid too late: put the seats back if still free (RG05)
        if b.tickets.filter(state="refunded").exists():
            for t in b.tickets.all():
                if SeatTicket.objects.filter(screening=t.screening, seat=t.seat, state="sold").exists():
                    log.warning("website_cinema %s paid after release, seat %s resold", b.number, t.seat)
                    continue
                SeatTicket.objects.filter(pk=t.pk).update(state="sold")
    b.state, b.paid_at = W.State.PAID, timezone.now()
    b.save(update_fields=["state", "paid_at", "updated_at"])
    emit("website_cinema.paid", b)
    return b


def cancel(b: W, actor=None, data=None) -> W:
    return release(b, reason="cancelled")


def cash(b: W, actor=None, data=None) -> W:
    """Paid at the box office."""
    return mark_paid(b)


def on_paid(event: str, payload: dict) -> None:
    if payload.get("kind") != "website_cinema.booking":
        return
    b = W.objects.filter(pk=int(payload.get("object_ref") or 0)).first()
    if b:
        with transaction.atomic():
            mark_paid(b)


def register() -> None:
    def safe(event, payload):
        try:
            on_paid(event, payload)
        except Exception:  # noqa: BLE001
            log.exception("website_cinema failed on payment %s", payload.get("id"))

    bus.subscribe("website_payments.paid", safe)
