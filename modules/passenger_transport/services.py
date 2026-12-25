"""Rules of module 64 (RG01–RG24, docs/02-fonctionnalites.md §2.4). Tickets are sold at a POS session (module 20)
or invoiced and paid at once (module 17)."""

from __future__ import annotations

import datetime as dt
import secrets
from decimal import ROUND_HALF_UP, Decimal

from django.apps import apps
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import assign_number, bill, collect, emit, payload, require

from .models import (
    Baggage,
    Bus,
    BusDocument,
    CashRemittance,
    CrewMember,
    Fare,
    LineStop,
    Parcel,
    ParcelEvent,
    PassengerType,
    SeatHold,
    Ticket,
    Timetable,
    Trip,
    TripCrew,
)

M = "passenger_transport"
CENT = Decimal("0.01")
ZERO = Decimal("0")


def _p(key, entity_id):
    return get_setting(M, key, entity=entity_id)


def _d(v) -> Decimal:
    return Decimal(str(v or 0))


def _pay(*, entity_id, label, amount, actor, origin, method="cash", pos_session=None, customer=None) -> str:
    """Sell at the POS session when one is open, else invoice and collect at once. Returns the sale reference."""
    if pos_session is not None:
        from modules.pos.services import checkout

        order = checkout(
            pos_session,
            lines=[{"label": label, "quantity": 1, "unit_price": amount}],
            payments=[{"method": method, "amount": amount}],
            origin=origin,
            actor=actor,
        )
        return order.number
    inv = bill(
        entity_id=entity_id,
        customer=customer,
        actor=actor,
        origin=origin,
        lines=[{"label": label, "quantity": 1, "unit_price": amount, "tax_rate": 0}],
    )
    collect(inv, amount=inv.total, actor=actor, method=method)
    return inv.number


# ── RG01–RG03 Seats and fares ─────────────────────────────────────────────────────────────────


def stop_index(trip: Trip, station_id) -> int:
    stop = LineStop.objects.filter(line_id=trip.line_id, station_id=station_id).first()
    require(stop is not None, "RG03", _("This station is not served by the line."))
    return stop.order


def segment(trip: Trip, origin_id, destination_id) -> tuple[int, int]:
    a, b = stop_index(trip, origin_id), stop_index(trip, destination_id)
    require(a < b, "RG03", _("The destination must come after the origin."))
    return a, b


def _overlaps(trip, origin_id, destination_id, a: int, b: int) -> bool:
    ta, tb = stop_index(trip, origin_id), stop_index(trip, destination_id)
    return ta < b and a < tb


def free_seats(trip: Trip, origin_id, destination_id, *, exclude_hold=None) -> list[int]:
    """RG01 a seat is free on a segment when no valid ticket nor live hold (RG13) overlaps it."""
    a, b = segment(trip, origin_id, destination_id)
    taken = {
        t.seat
        for t in trip.tickets.filter(status__in=["paid", "boarded"])
        if _overlaps(trip, t.origin_id, t.destination_id, a, b)
    }
    holds = trip.holds.filter(status="held", expires_at__gt=timezone.now())
    if exclude_hold:
        holds = holds.exclude(pk=exclude_hold)
    taken |= {h.seat for h in holds if _overlaps(trip, h.origin_id, h.destination_id, a, b)}
    return [s for s in trip.bus.seat_numbers() if s not in taken]


def fare(trip: Trip, origin_id, destination_id, passenger_type: PassengerType | None = None) -> Decimal:
    """RG03 approved fare × class coefficient (VIP without class: P03) − passenger-type discount (RG17)."""
    f = Fare.objects.filter(line_id=trip.line_id, origin_id=origin_id, destination_id=destination_id).first()
    require(f is not None, "RG03", _("No fare for this journey."))
    price = f.price
    if trip.bus.travel_class_id:
        price = price * trip.bus.travel_class.coefficient
    elif trip.bus.comfort == "vip":
        price = price * _d(_p("fare.vip_coefficient", trip.entity_id))
    if passenger_type is not None and passenger_type.discount:
        price = price * (100 - passenger_type.discount) / 100
    return price.quantize(CENT, ROUND_HALF_UP)


def _sales_open(trip: Trip) -> None:
    """RG02 sales close P02 minutes before departure (except during boarding)."""
    require(trip.status in ("scheduled", "boarding"), "RG02", _("Sales are closed for this trip."))
    closing = trip.departure - dt.timedelta(minutes=int(_p("sales.close_minutes", trip.entity_id)))
    require(timezone.now() <= closing or trip.status == "boarding", "RG02", _("Sales are closed for this trip."))


@transaction.atomic
def sell_ticket(
    *,
    trip: Trip,
    origin_id,
    destination_id,
    passenger_name: str,
    actor,
    seat: int | None = None,
    passenger_phone: str = "",
    id_document: str = "",
    pos_session=None,
    method: str = "cash",
    passenger_type_id=None,
    hold: SeatHold | None = None,
    station_id=None,
) -> Ticket:
    """F03 sale: seat free on the segment (RG01), sales open (RG02), identity (RG09), paid at once."""
    trip = Trip.objects.select_for_update().get(pk=trip.pk)
    ensure_perm(actor, f"{M}.sell_ticket", entity_id=trip.entity_id)
    _sales_open(trip)
    if _p("passenger.id_required", trip.entity_id):
        require(bool(id_document), "RG09", _("The passenger's identity document is required."), "id_document")
    ptype = PassengerType.objects.get(pk=passenger_type_id, entity_id=trip.entity_id) if passenger_type_id else None
    free = free_seats(trip, origin_id, destination_id, exclude_hold=hold.pk if hold else None)
    require(bool(free), "RG01", _("The bus is full on this segment."))
    seat = int(seat) if seat else free[0]
    require(seat in free, "RG01", _("This seat is taken on this segment."), "seat")
    t = Ticket(
        entity_id=trip.entity_id,
        trip=trip,
        origin_id=origin_id,
        destination_id=destination_id,
        seat=seat,
        passenger_name=passenger_name,
        passenger_phone=passenger_phone,
        id_document=id_document,
        passenger_type=ptype,
        price=fare(trip, origin_id, destination_id, ptype),
        sold_at_station_id=station_id or origin_id,
        created_by=actor,
    )
    assign_number(t, module=M, setting="numbering.ticket_pattern", name="ticket")
    label = _("Ticket %(n)s — %(l)s") % {"n": t.number, "l": trip.line.code}
    t.sale_ref = _pay(
        entity_id=trip.entity_id,
        label=label,
        amount=t.price,
        actor=actor,
        origin=f"{M}.ticket",
        method=method,
        pos_session=pos_session,
    )
    t.save()
    if hold is not None:
        SeatHold.objects.filter(pk=hold.pk).update(status="sold", ticket=t)
    emit("passenger_transport.ticket.sold", payload(t, actor, trip=trip.pk))
    return t


def sell_action(trip: Trip, actor, data) -> Ticket:
    return sell_ticket(
        trip=trip,
        actor=actor,
        origin_id=data.get("origin_id"),
        destination_id=data.get("destination_id"),
        passenger_name=data.get("passenger_name", ""),
        seat=data.get("seat"),
        passenger_phone=data.get("passenger_phone", ""),
        id_document=data.get("id_document", ""),
        passenger_type_id=data.get("passenger_type_id"),
        method=data.get("method") or "cash",
    )


def hold_seat(trip: Trip, actor, data) -> SeatHold:
    """RG13 hold a seat for P12 minutes before payment (phone booking)."""
    _sales_open(trip)
    origin_id, destination_id = data.get("origin_id"), data.get("destination_id")
    free = free_seats(trip, origin_id, destination_id)
    require(bool(free), "RG01", _("The bus is full on this segment."))
    seat = int(data.get("seat") or free[0])
    require(seat in free, "RG01", _("This seat is taken on this segment."), "seat")
    minutes = int(_p("hold.minutes", trip.entity_id))
    return SeatHold.objects.create(
        entity_id=trip.entity_id,
        trip=trip,
        origin_id=origin_id,
        destination_id=destination_id,
        seat=seat,
        passenger_name=data.get("passenger_name", ""),
        passenger_phone=data.get("passenger_phone", ""),
        expires_at=timezone.now() + dt.timedelta(minutes=minutes),
        created_by=actor,
    )


def sell_hold(h: SeatHold, actor, data) -> Ticket:
    """The held seat is paid: it becomes a ticket (same seat)."""
    require(h.status == "held" and h.expires_at > timezone.now(), "RG13", _("The hold has expired."))
    return sell_ticket(
        trip=h.trip,
        origin_id=h.origin_id,
        destination_id=h.destination_id,
        passenger_name=h.passenger_name,
        passenger_phone=h.passenger_phone,
        seat=h.seat,
        actor=actor,
        id_document=data.get("id_document", ""),
        passenger_type_id=data.get("passenger_type_id"),
        method=data.get("method") or "cash",
        hold=h,
    )


def release_hold(h: SeatHold, actor, data) -> SeatHold:
    require(h.status == "held", "RG13", _("The hold is closed."))
    h.status = "released"
    h.save(update_fields=["status", "updated_at"])
    return h


def guard_cancel_ticket(t: Ticket, actor, data) -> None:
    """RG04 refund = price × P04 % when cancelled ≥ P05 hours before departure, else nothing."""
    hours = (t.trip.departure - timezone.now()).total_seconds() / 3600
    require(t.trip.status in ("scheduled", "boarding"), "RG04", _("The trip has left."))
    rate = _d(_p("refund.rate", t.entity_id)) if hours >= int(_p("refund.min_hours", t.entity_id)) else ZERO
    t.refunded = (t.price * rate / 100).quantize(CENT, ROUND_HALF_UP)


def guard_board(t: Ticket, actor, data) -> None:
    require(t.trip.status == "boarding", "RG05", _("Boarding has not started."))
    t.boarded_at = timezone.now()


def scan(trip: Trip, actor, data) -> Ticket:
    """RG05 boarding by scanning the ticket number: it must belong to this trip and be paid."""
    from .workflows import ticket_flow

    number = (data.get("ticket_number") or "").strip()
    t = Ticket.objects.filter(entity_id=trip.entity_id, number=number).first()
    require(t is not None and t.trip_id == trip.pk, "RG05", _("This ticket is not for this trip."), "ticket_number")
    require(t.status == "paid", "RG05", _("Ticket already used or cancelled."), "ticket_number")
    return ticket_flow.run(t, "board", actor=actor)


# ── RG10–RG12 Crew, documents, timetables ─────────────────────────────────────────────────────


def trip_minutes(trip: Trip) -> int:
    last = trip.line.stops.order_by("-order").first()
    return last.minutes_from_start if last else 0


def validate_crew(tc: TripCrew) -> None:
    """RG10 licence of the required category and medical fitness valid at departure; daily driving ≤ P13."""
    m, trip = tc.member, tc.trip
    day = timezone.localtime(trip.departure).date()
    require(m.is_active, "RG10", _("This crew member is inactive."), "member")
    if m.role == "driver":
        cats = [c.strip().upper() for c in str(_p("crew.licence_categories", trip.entity_id)).split(",") if c.strip()]
        require(
            not cats or (m.licence_category or "").upper() in cats,
            "RG10",
            _("Licence category not allowed for coaches."),
            "member",
        )
        require(
            m.licence_expires is not None and m.licence_expires >= day,
            "RG10",
            _("The driving licence is not valid on the day of the trip."),
            "member",
        )
        require(m.medical_until is None or m.medical_until >= day, "RG10", _("Medical fitness expired."), "member")
        if not tc.driving_minutes:
            drivers = trip.crew.filter(member__role="driver").exclude(pk=tc.pk).count() + 1
            tc.driving_minutes = trip_minutes(trip) // drivers
        others = (
            TripCrew.objects.filter(member=m, trip__departure__date=day)
            .exclude(trip=trip)
            .exclude(trip__status="cancelled")
            .aggregate(n=Sum("driving_minutes"))["n"]
            or 0
        )
        limit = int(_p("driving.max_daily_minutes", trip.entity_id))
        require(
            not limit or others + tc.driving_minutes <= limit,
            "RG10",
            _("Daily driving time exceeded (%(n)s min).") % {"n": limit},
            "member",
        )


def documents_missing(bus: Bus, day: dt.date) -> list[str]:
    """RG12 kinds whose latest document ends before `day` (insurance and inspection always; licence if any)."""
    out = []
    for kind in ("insurance", "inspection", "licence"):
        last = BusDocument.objects.filter(bus=bus, kind=kind).order_by("-valid_until").first()
        if last is None:
            if kind != "licence":
                out.append(kind)
        elif last.valid_until < day:
            out.append(kind)
    return out


def validate_trip(t: Trip) -> None:
    require(t.bus.status == "in_service", "RG12", _("This bus is not in service."), "bus")
    if t.pk is None:
        clash = Trip.objects.filter(
            bus=t.bus,
            status__in=["scheduled", "boarding", "departed"],
            departure__gt=t.departure - dt.timedelta(minutes=trip_minutes(t)),
            departure__lt=t.departure + dt.timedelta(minutes=trip_minutes(t)),
        )
        require(not clash.exists(), "RG12", _("The bus is on another trip at that time."), "bus")


def guard_depart(trip: Trip, actor, data) -> None:
    """RG10 crew on board (continuous driving ≤ P14 per driver); RG12 bus documents valid."""
    if _p("crew.required", trip.entity_id):
        drivers = trip.crew.filter(member__role="driver").count()
        require(drivers >= 1, "RG10", _("Assign a driver before departure."))
        limit = int(_p("driving.max_continuous_minutes", trip.entity_id))
        require(
            not limit or trip_minutes(trip) <= limit * drivers,
            "RG10",
            _("Trip longer than the continuous driving time: add a second driver."),
        )
    if _p("documents.block_expired", trip.entity_id):
        missing = documents_missing(trip.bus, timezone.localdate())
        require(not missing, "RG12", _("Bus documents not valid: %(k)s") % {"k": ", ".join(missing)})


def generate_trips(*, entity_id: int, start: dt.date | None = None, days: int | None = None, actor=None) -> int:
    """RG11 create the trips of the active timetables for the coming days (no duplicate)."""
    start = start or timezone.localdate()
    days = int(_p("timetable.horizon_days", entity_id)) if days is None else days
    created = 0
    for tt in Timetable.objects.filter(
        entity_id=entity_id, is_active=True, bus__isnull=False, line__is_active=True
    ).select_related("line", "bus"):
        for i in range(days):
            day = start + dt.timedelta(days=i)
            if day < tt.valid_from or (tt.valid_until and day > tt.valid_until):
                continue
            if str(day.isoweekday()) not in tt.weekdays:
                continue
            when = timezone.make_aware(dt.datetime.combine(day, tt.departure_time))
            if Trip.objects.filter(timetable=tt, departure=when).exists() or tt.bus.status != "in_service":
                continue
            Trip.objects.create(
                entity_id=entity_id, line=tt.line, bus=tt.bus, timetable=tt, departure=when, created_by=actor
            )
            created += 1
    return created


def generate_action(tt: Timetable, actor, data) -> dict:
    return {"created": generate_trips(entity_id=tt.entity_id, days=int(data.get("days") or 0) or None, actor=actor)}


# ── Trip life cycle ───────────────────────────────────────────────────────────────────────────


def track(p: Parcel, status: str, station_id=None, note: str = "", actor=None) -> None:
    ParcelEvent.objects.create(
        entity_id=p.entity_id,
        parcel=p,
        status=status,
        station_id=station_id,
        at=timezone.now(),
        note=note,
        created_by=actor,
    )


def effect_depart(trip: Trip, actor, data) -> None:
    """RG05 at departure the unboarded tickets leaving from the origin become no-shows; parcels on board."""
    trip.departed_at = timezone.now()
    trip.km_out = trip.bus.mileage
    first = trip.line.stops.order_by("order").first()
    trip.tickets.filter(status="paid", origin_id=first.station_id).update(status=Ticket.Status.NO_SHOW)
    trip.holds.filter(status="held").update(status="released")
    for p in trip.parcels.filter(status="registered"):
        Parcel.objects.filter(pk=p.pk).update(status=Parcel.Status.LOADED)
        track(p, "loaded", p.origin_id, actor=actor)


def effect_arrive(trip: Trip, actor, data) -> None:
    trip.arrived_at = timezone.now()
    km = int(data.get("km") or 0)
    if km:
        require(km >= (trip.km_out or 0), "RG05", _("The odometer is below its value at departure."), "km")
        trip.km_in = km
        Bus.objects.filter(pk=trip.bus_id).update(mileage=km)
    for p in trip.parcels.filter(status="loaded"):
        Parcel.objects.filter(pk=p.pk).update(status=Parcel.Status.ARRIVED, arrived_at=trip.arrived_at)
        track(p, "arrived", p.destination_id, actor=actor)
        emit(
            "passenger_transport.parcel.arrived",
            payload(p, actor, receiver_phone=p.receiver_phone, pickup_code=p.pickup_code),
        )


def effect_cancel_trip(trip: Trip, actor, data) -> None:
    """RG06 a cancelled trip refunds every ticket in full; holds released; parcels wait for another trip."""
    for t in trip.tickets.filter(status="paid"):
        t.status, t.refunded, t.status_reason = Ticket.Status.CANCELLED, t.price, _("Trip cancelled")
        t.save(update_fields=["status", "refunded", "status_reason"])
    trip.holds.filter(status="held").update(status="released")
    trip.parcels.filter(status="registered").update(trip=None)


def validate_incident(i) -> None:
    """A trip incident adds its delay to the trip; passengers are told (N04)."""
    if i.pk is None and i.delay_minutes:
        Trip.objects.filter(pk=i.trip_id).update(delay_minutes=i.trip.delay_minutes + i.delay_minutes)
        emit("passenger_transport.trip.delayed", payload(i.trip, None, delay=i.delay_minutes, kind=i.kind))


def manifest(trip: Trip, actor=None, data=None) -> dict:
    """R01 passenger manifest of a trip (required by the transport authority), with the crew."""
    return {
        "trip": str(trip),
        "bus": trip.bus.plate,
        "crew": [{"name": c.member.full_name, "role": c.member.role} for c in trip.crew.select_related("member")],
        "passengers": [
            {
                "seat": t.seat,
                "name": t.passenger_name,
                "id": t.id_document,
                "from": t.origin.name,
                "to": t.destination.name,
                "status": t.status,
            }
            for t in trip.tickets.exclude(status="cancelled").select_related("origin", "destination").order_by("seat")
        ],
    }


# ── RG14 Baggage ──────────────────────────────────────────────────────────────────────────────


def validate_baggage(b: Baggage) -> None:
    """RG14 excess = weight beyond the class allowance (P17 without class) × P18."""
    t = b.ticket
    require(t.status in ("paid", "boarded"), "RG14", _("The ticket is not valid."))
    if not b.tag:
        b.tag = f"{t.number[-6:] if t.number else t.pk}-{t.baggage.count() + 1}"
    cls = t.trip.bus.travel_class
    free = _d(cls.free_baggage_kg if cls else _p("baggage.free_kg", t.entity_id))
    already = sum((x.weight_kg for x in t.baggage.exclude(pk=b.pk)), ZERO)
    excess = max(already + b.weight_kg - free, ZERO) - max(already - free, ZERO)
    b.excess_fee = (excess * _d(_p("baggage.price_per_kg", t.entity_id))).quantize(CENT, ROUND_HALF_UP)


def pay_baggage(b: Baggage, actor, data) -> Baggage:
    require(b.excess_fee > 0 and not b.sale_ref, "RG14", _("Nothing to pay."))
    b.sale_ref = _pay(
        entity_id=b.entity_id,
        label=_("Excess baggage %(t)s") % {"t": b.tag},
        amount=b.excess_fee,
        actor=actor,
        origin=f"{M}.baggage",
        method=data.get("method") or "cash",
    )
    b.save(update_fields=["sale_ref", "updated_at"])
    return b


# ── RG07, RG08, RG16 Parcels ──────────────────────────────────────────────────────────────────


def parcel_price(entity_id: int, weight: Decimal, value: Decimal) -> Decimal:
    """RG07 price = base + weight × rate per kg + declared value × insurance %."""
    return (
        _d(_p("parcel.base_price", entity_id))
        + weight * _d(_p("parcel.price_per_kg", entity_id))
        + value * _d(_p("parcel.insurance_rate", entity_id)) / 100
    ).quantize(CENT, ROUND_HALF_UP)


def validate_parcel(p: Parcel) -> None:
    if not p.pk:
        p.price = parcel_price(p.entity_id, p.weight_kg, p.declared_value)
        p.pickup_code = f"{secrets.randbelow(10**6):06d}"
    if p.trip_id:
        loaded = sum((x.weight_kg for x in p.trip.parcels.exclude(pk=p.pk).exclude(status="returned")), ZERO)
        require(loaded + p.weight_kg <= p.trip.bus.parcel_capacity_kg, "RG07", _("The bus hold is full."), "trip")
        require(
            stop_index(p.trip, p.origin_id) < stop_index(p.trip, p.destination_id),
            "RG03",
            _("The destination must come after the origin."),
            "destination",
        )


def invoice_parcel(p: Parcel, actor, data) -> Parcel:
    ensure_perm(actor, f"{M}.change_parcel", entity_id=p.entity_id)
    require(p.invoice_id is None, "RG07", _("Already invoiced."))
    p.invoice = bill(
        entity_id=p.entity_id,
        customer=p.sender,
        actor=actor,
        origin=f"{M}.parcel:{p.pk}",
        lines=[{"label": _("Parcel %(n)s") % {"n": p.number}, "quantity": 1, "unit_price": p.price, "tax_rate": 0}],
    )
    collect(p.invoice, amount=p.invoice.total, actor=actor, method=data.get("method", "cash"))
    p.save(update_fields=["invoice"])
    return p


def storage_fee(p: Parcel, on: dt.date | None = None) -> Decimal:
    """RG16 storage fee per day beyond P20 free days at the destination station."""
    if not p.arrived_at:
        return ZERO
    on = on or timezone.localdate()
    days = (on - timezone.localtime(p.arrived_at).date()).days - int(_p("parcel.free_storage_days", p.entity_id))
    return (max(days, 0) * _d(_p("parcel.storage_fee_per_day", p.entity_id))).quantize(CENT)


def guard_deliver_parcel(p: Parcel, actor, data) -> None:
    """RG08 the receiver gives the pickup code; RG16 storage fee paid at the counter."""
    require(str(data.get("pickup_code", "")) == p.pickup_code, "RG08", _("Wrong pickup code."), "pickup_code")
    if _p("parcel.paid_before_handover", p.entity_id):
        require(p.invoice_id is not None, "RG07", _("The parcel is not paid."))
    fee = storage_fee(p)
    if fee:
        p.storage_fee = fee
        _pay(
            entity_id=p.entity_id,
            label=_("Storage of parcel %(n)s") % {"n": p.number},
            amount=fee,
            actor=actor,
            origin=f"{M}.parcel_storage:{p.pk}",
            method=data.get("method") or "cash",
        )
    p.delivered_at = timezone.now()
    audit.log(actor=actor, action="parcel.handover", obj=p, data={"to": p.receiver_name})


def effect_deliver_parcel(p: Parcel, actor, data) -> None:
    track(p, "delivered", p.destination_id, actor=actor)


def effect_return_parcel(p: Parcel, actor, data) -> None:
    track(p, "returned", p.origin_id, note=p.status_reason, actor=actor)


def on_parcel_created(sender, instance, created, **kw) -> None:
    if created and not kw.get("raw"):
        track(instance, "registered", instance.origin_id, actor=instance.created_by)


# ── RG15 Station cash ─────────────────────────────────────────────────────────────────────────


def expected_cash(r: CashRemittance) -> Decimal:
    """Tickets sold at the station that day (net of refunds), excess baggage and parcels registered there."""
    tickets = Ticket.objects.filter(entity_id=r.entity_id, sold_at_station=r.station, created_at__date=r.day)
    if r.agent_id:
        tickets = tickets.filter(created_by_id=r.agent_id)
    total = sum((t.price - t.refunded for t in tickets), ZERO)
    total += sum((b.excess_fee for b in Baggage.objects.filter(ticket__in=tickets).exclude(sale_ref="")), ZERO)
    parcels = Parcel.objects.filter(
        entity_id=r.entity_id, origin=r.station, created_at__date=r.day, invoice__isnull=False
    )
    if r.agent_id:
        parcels = parcels.filter(created_by_id=r.agent_id)
    return total + sum((p.price for p in parcels), ZERO)


def validate_remittance(r: CashRemittance) -> None:
    require(r.status in ("open", "disputed"), "RG15", _("The remittance is closed."))
    r.expected = expected_cash(r)
    r.gap = r.declared - r.expected


def guard_validate_remittance(r: CashRemittance, actor, data) -> None:
    """RG15 a gap beyond the tolerance P19 cannot be validated (it is disputed with a reason)."""
    validate_remittance(r)
    tol = _d(_p("cash.tolerance", r.entity_id))
    require(
        abs(r.gap) <= tol or r.status == "disputed",
        "RG15",
        _("Gap of %(g)s beyond the tolerance: dispute it with a reason.") % {"g": r.gap},
    )
    if r.pk:
        Ticket.objects.filter(entity_id=r.entity_id, sold_at_station=r.station, created_at__date=r.day).filter(
            **({"created_by_id": r.agent_id} if r.agent_id else {})
        ).update(remittance=r)


def guard_dispute(r: CashRemittance, actor, data) -> None:
    validate_remittance(r)
    emit("passenger_transport.cash.gap", payload(r, actor, gap=str(r.gap), station=r.station.name))


# ── Complaints ────────────────────────────────────────────────────────────────────────────────


def validate_complaint(c) -> None:
    if c.pk is None:
        c.due_on = timezone.localdate() + dt.timedelta(days=int(_p("complaint.answer_days", c.entity_id)))


def guard_answer(c, actor, data) -> None:
    answer = (data.get("answer") or c.answer or "").strip()
    require(bool(answer), "RG18", _("Write the answer."), "answer")
    c.answer = answer
    if data.get("compensation"):
        c.compensation = _d(data["compensation"])


# ── Bus maintenance and the garage (module 49) ────────────────────────────────────────────────


def _garage():
    if not apps.is_installed("modules.garage"):
        return None
    from modules.garage import services as garage  # public interface of 49 (open_repair_order)

    return garage


def effect_maintenance(bus: Bus, actor, data) -> None:
    """RG19 the bus leaves service; scheduled trips must be reassigned; a repair order opens in 49 (P24)."""
    garage = _garage()
    if garage and _p("garage.auto_order", bus.entity_id):
        from modules.contacts.models import Contact
        from omni.core.models import Entity

        name = Entity.objects.get(pk=bus.entity_id).name
        owner = Contact.objects.filter(entity_id=bus.entity_id, name=name).first() or Contact.objects.create(
            entity_id=bus.entity_id, name=name, kind="company"
        )
        order = garage.open_repair_order(
            entity_id=bus.entity_id,
            plate=bus.plate,
            complaint=bus.status_reason,
            mileage=bus.mileage,
            owner=owner,
            make=bus.make or "—",
            source="internal",
            source_ref=f"{M}.bus:{bus.pk}",
            actor=actor,
        )
        bus.garage_order_ref = order.number
    emit("passenger_transport.bus.unavailable", payload(bus, actor, plate=bus.plate, reason=bus.status_reason))


def guard_maintenance(bus: Bus, actor, data) -> None:
    soon = timezone.now() + dt.timedelta(hours=24)
    require(
        not Trip.objects.filter(bus=bus, status__in=["boarding", "departed"]).exists(),
        "RG19",
        _("The bus is on the road."),
    )
    require(
        not Trip.objects.filter(bus=bus, status="scheduled", departure__lt=soon).exists() or data.get("force"),
        "RG19",
        _("Trips in the next 24 h use this bus: reassign them first."),
    )


def effect_back_in_service(bus: Bus, actor, data) -> None:
    bus.garage_order_ref, bus.status_reason = "", ""


def on_garage_delivered(event: str, data: dict) -> None:
    """49 delivered the repair order of a bus: back in service."""
    number = data.get("number")
    if number:
        Bus.objects.filter(entity_id=data.get("entity_id"), garage_order_ref=number, status="maintenance").update(
            status="in_service", garage_order_ref="", status_reason=""
        )


# ── Reports and daily task ────────────────────────────────────────────────────────────────────


def load_factor(*, entity_id: int, start, end) -> list[dict]:
    """R02 fill rate by line: seats sold / seats offered on the trips of the period."""
    out = {}
    for trip in (
        Trip.objects.filter(entity_id=entity_id, departure__gte=start, departure__lt=end)
        .exclude(status="cancelled")
        .select_related("line", "bus")
    ):
        row = out.setdefault(trip.line.code, {"line": trip.line.name, "trips": 0, "seats": 0, "sold": 0})
        row["trips"] += 1
        row["seats"] += len(trip.bus.seat_numbers())
        row["sold"] += trip.tickets.exclude(status="cancelled").count()
    for row in out.values():
        row["rate"] = round(row["sold"] * 100 / row["seats"], 1) if row["seats"] else 0.0
    return sorted(out.values(), key=lambda r: -r["rate"])


def trip_result(trip: Trip) -> dict:
    """R03 trip profitability: tickets (net), baggage, parcels − expenses."""
    tickets = sum((t.price - t.refunded for t in trip.tickets.all()), ZERO)
    baggage = sum((b.excess_fee for b in Baggage.objects.filter(ticket__trip=trip).exclude(sale_ref="")), ZERO)
    parcels = sum((p.price for p in trip.parcels.exclude(status="returned")), ZERO)
    expenses = sum((e.amount for e in trip.expenses.all()), ZERO)
    return {
        "trip": str(trip),
        "tickets": tickets,
        "baggage": baggage,
        "parcels": parcels,
        "expenses": expenses,
        "result": tickets + baggage + parcels - expenses,
    }


def result_action(trip: Trip, actor, data) -> dict:
    return trip_result(trip)


def cash_gaps(*, entity_id: int, start: dt.date, end: dt.date) -> list[dict]:
    """R04 remittances with a gap, by station."""
    return [
        {
            "station": r.station.name,
            "day": r.day,
            "expected": r.expected,
            "declared": r.declared,
            "gap": r.gap,
            "status": r.status,
        }
        for r in CashRemittance.objects.filter(entity_id=entity_id, day__gte=start, day__lte=end)
        .exclude(gap=0)
        .select_related("station")
        .order_by("day")
    ]


def driving_time(*, entity_id: int, start: dt.date, end: dt.date) -> list[dict]:
    """R05 driving minutes per driver on the period."""
    rows = (
        TripCrew.objects.filter(
            entity_id=entity_id, member__role="driver", trip__departure__date__gte=start, trip__departure__date__lte=end
        )
        .exclude(trip__status="cancelled")
        .values("member__full_name")
        .annotate(minutes=Sum("driving_minutes"))
        .order_by("-minutes")
    )
    return [{"driver": r["member__full_name"], "minutes": r["minutes"]} for r in rows]


def daily(entity_id: int) -> dict:
    """Scheduled task: generate trips (RG11), release expired holds (RG13), remind uncollected parcels and
    overdue complaints, flag crew documents expiring within 30 days."""
    from .models import Complaint

    out = {"trips": generate_trips(entity_id=entity_id), "holds": 0, "parcels": 0, "complaints": 0, "crew": 0}
    out["holds"] = SeatHold.objects.filter(entity_id=entity_id, status="held", expires_at__lte=timezone.now()).update(
        status="released"
    )
    limit = timezone.now() - dt.timedelta(days=int(_p("parcel.return_after_days", entity_id)))
    for p in Parcel.objects.filter(entity_id=entity_id, status="arrived", arrived_at__lt=limit):
        emit("passenger_transport.parcel.uncollected", payload(p, None, receiver_phone=p.receiver_phone))
        out["parcels"] += 1
    out["complaints"] = Complaint.objects.filter(
        entity_id=entity_id, status="open", due_on__lt=timezone.localdate()
    ).count()
    soon = timezone.localdate() + dt.timedelta(days=30)
    out["crew"] = CrewMember.objects.filter(entity_id=entity_id, is_active=True, licence_expires__lt=soon).count()
    return out
