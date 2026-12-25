"""Module 64 v0.2: segment seats and holds, fares by class and passenger type, sale closing, refunds, crew and
driving time, bus documents, timetables, boarding scan, manifest, baggage, parcels with tracking and storage,
station cash, complaints, garage link, reports, API and rights."""

import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.passenger_transport import services as s
from modules.passenger_transport.models import (
    Baggage,
    Bus,
    BusDocument,
    CashRemittance,
    Complaint,
    CrewMember,
    Fare,
    Line,
    LineStop,
    Parcel,
    ParcelEvent,
    PassengerType,
    SeatHold,
    SeatLayout,
    Station,
    Ticket,
    Timetable,
    TravelClass,
    Trip,
    TripCrew,
    TripExpense,
    TripIncident,
)
from modules.passenger_transport.workflows import (
    bus_flow,
    complaint_flow,
    parcel_flow,
    remittance_flow,
    ticket_flow,
    trip_flow,
)
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import UserFactory, contact
from omni.vertical import BusinessRuleError, InvalidTransition
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world

FAR = dt.date(2040, 1, 1)


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("passenger_transport")
    w.dla, w.eda, w.yde = (Station.objects.create(entity=w.a, code=c, name=n, city=n) for c, n in
                           (("dla", "Douala"), ("eda", "Edéa"), ("yde", "Yaoundé")))
    w.line = Line.objects.create(entity=w.a, code="DY", name="Douala – Yaoundé")
    for i, (st, minutes) in enumerate(((w.dla, 0), (w.eda, 90), (w.yde, 240))):
        LineStop.objects.create(entity=w.a, line=w.line, station=st, order=i, minutes_from_start=minutes)
    for o, d, p in ((w.dla, w.eda, 2000), (w.eda, w.yde, 4000), (w.dla, w.yde, 5000)):
        Fare.objects.create(entity=w.a, line=w.line, origin=o, destination=d, price=Decimal(p))
    w.bus = Bus.objects.create(entity=w.a, plate="LT-1", seats=2, parcel_capacity_kg=30)
    for kind in ("insurance", "inspection"):
        BusDocument.objects.create(entity=w.a, bus=w.bus, kind=kind, valid_until=FAR)
    w.trip = Trip.objects.create(entity=w.a, line=w.line, bus=w.bus, departure=timezone.now() + dt.timedelta(days=2))
    w.driver = CrewMember.objects.create(entity=w.a, full_name="Jean Chauffeur", licence_number="D-1",
                                         licence_category="D", licence_expires=FAR)
    w.capture = django_capture_on_commit_callbacks
    return w


def setp(w, key, value):
    set_setting("passenger_transport", key, value, actor=UserFactory(is_superuser=True), target_id=w.a.pk)


def sell(w, o, d, name="Voyageur", trip=None, **kw):
    return s.sell_ticket(trip=trip or w.trip, origin_id=o.pk, destination_id=d.pk, passenger_name=name,
                         actor=w.manager, id_document="CNI-1", **kw)


def crew(w, trip=None, member=None, minutes=0):
    tc = TripCrew(entity=w.a, trip=trip or w.trip, member=member or w.driver, driving_minutes=minutes)
    s.validate_crew(tc)
    tc.save()
    return tc


def go(w, trip=None):
    trip = trip or w.trip
    trip_flow.run(trip, "board", actor=w.manager)
    return trip_flow.run(trip, "depart", actor=w.manager)


def test_contract_defaults(w):
    assert_contract("passenger_transport")
    assert_defaults_idempotent("passenger_transport", w.a)
    assert SeatLayout.objects.get(entity=w.a, code="coach50").seat_numbers()[0] == 3


def test_rg01_rg03_seats_reused_on_disjoint_segments(w):
    t1 = sell(w, w.dla, w.eda)
    assert t1.price == Decimal("2000") and t1.sale_ref and t1.number.startswith("BIL-")
    assert t1.sold_at_station_id == w.dla.pk
    sell(w, w.dla, w.yde)
    t3 = sell(w, w.eda, w.yde)                                       # seat of t1 is free after Edéa
    assert t3.seat == t1.seat
    with pytest.raises(BusinessRuleError, match="RG01"):
        sell(w, w.dla, w.yde)
    with pytest.raises(BusinessRuleError, match="RG03"):
        sell(w, w.yde, w.dla)


def test_rg03_rg17_class_and_passenger_type(w):
    vip = TravelClass.objects.get(entity=w.a, code="vip")
    Bus.objects.filter(pk=w.bus.pk).update(travel_class=vip)
    w.trip.refresh_from_db()
    child = PassengerType.objects.get(entity=w.a, code="child")
    t = sell(w, w.dla, w.yde, passenger_type_id=child.pk)
    assert t.price == Decimal("3750.00")                             # 5 000 × 1.5 − 50 %


def test_rg09_id_required(w):
    with pytest.raises(BusinessRuleError, match="RG09"):
        s.sell_ticket(trip=w.trip, origin_id=w.dla.pk, destination_id=w.yde.pk, passenger_name="X", actor=w.manager)


def test_rg13_seat_hold_blocks_then_sells(w):
    h = s.hold_seat(w.trip, w.manager, {"origin_id": w.dla.pk, "destination_id": w.yde.pk, "passenger_name": "Tel"})
    assert h.seat not in s.free_seats(w.trip, w.dla.pk, w.yde.pk)
    t = s.sell_hold(h, w.manager, {"id_document": "CNI-9"})
    assert t.seat == h.seat and SeatHold.objects.get(pk=h.pk).status == "sold"
    late = s.hold_seat(w.trip, w.manager, {"origin_id": w.dla.pk, "destination_id": w.yde.pk, "passenger_name": "B"})
    SeatHold.objects.filter(pk=late.pk).update(expires_at=timezone.now() - dt.timedelta(minutes=1))
    assert late.seat in s.free_seats(w.trip, w.dla.pk, w.yde.pk)
    with pytest.raises(BusinessRuleError, match="RG13"):
        s.sell_hold(SeatHold.objects.get(pk=late.pk), w.manager, {"id_document": "X"})


def test_rg04_refund_and_rg06_trip_cancel(w):
    t = ticket_flow.run(sell(w, w.dla, w.yde), "cancel", actor=w.manager, data={"reason": "Empêchement"})
    assert t.refunded == Decimal("4000.00")
    t2 = sell(w, w.dla, w.yde)
    trip_flow.run(w.trip, "cancel", actor=w.manager, data={"reason": "Panne"})
    assert Ticket.objects.get(pk=t2.pk).refunded == Decimal("5000")


def test_rg10_crew_required_licence_and_driving_time(w):
    trip_flow.run(w.trip, "board", actor=w.manager)
    with pytest.raises(BusinessRuleError, match="RG10"):
        trip_flow.run(w.trip, "depart", actor=w.manager)
    old = CrewMember.objects.create(entity=w.a, full_name="Permis B", licence_category="B", licence_expires=FAR)
    with pytest.raises(BusinessRuleError, match="RG10"):
        crew(w, member=old)
    setp(w, "driving.max_continuous_minutes", 200)
    crew(w)
    with pytest.raises(BusinessRuleError, match="RG10"):                # 240 min > 200 for one driver
        trip_flow.run(w.trip, "depart", actor=w.manager)
    second = CrewMember.objects.create(entity=w.a, full_name="Second", licence_category="D", licence_expires=FAR)
    crew(w, member=second)
    trip_flow.run(w.trip, "depart", actor=w.manager)
    other = Trip.objects.create(entity=w.a, line=w.line, bus=Bus.objects.create(entity=w.a, plate="LT-2", seats=10),
                                departure=w.trip.departure)
    with pytest.raises(BusinessRuleError, match="RG10"):                # 240 + 400 > 540 min that day
        crew(w, trip=other, minutes=400)


def test_rg12_bus_documents_block_departure(w):
    crew(w)
    BusDocument.objects.filter(bus=w.bus, kind="inspection").update(valid_until=dt.date(2020, 1, 1))
    trip_flow.run(w.trip, "board", actor=w.manager)
    with pytest.raises(BusinessRuleError, match="RG12"):
        trip_flow.run(w.trip, "depart", actor=w.manager)


def test_rg05_scan_departure_no_show_and_manifest(w):
    crew(w)
    on_board = sell(w, w.dla, w.yde, "Paul")
    absent = sell(w, w.dla, w.eda, "Absent")
    trip_flow.run(w.trip, "board", actor=w.manager)
    with pytest.raises(BusinessRuleError, match="RG05"):
        s.scan(w.trip, w.manager, {"ticket_number": "BIL-NOPE"})
    assert s.scan(w.trip, w.manager, {"ticket_number": on_board.number}).status == "boarded"
    trip_flow.run(w.trip, "depart", actor=w.manager)
    assert Ticket.objects.get(pk=absent.pk).status == "no_show"
    m = s.manifest(w.trip)
    assert [p["name"] for p in m["passengers"]] == ["Paul", "Absent"] and m["crew"][0]["name"] == "Jean Chauffeur"


def test_rg11_timetable_generates_trips_once(w):
    tomorrow = timezone.localdate() + dt.timedelta(days=1)
    Timetable.objects.create(entity=w.a, line=w.line, bus=w.bus, departure_time=dt.time(7, 30), valid_from=tomorrow)
    assert s.generate_trips(entity_id=w.a.pk, start=tomorrow, days=3) == 3
    assert s.generate_trips(entity_id=w.a.pk, start=tomorrow, days=3) == 0


def test_rg14_baggage_excess(w):
    t = sell(w, w.dla, w.yde)
    b = Baggage(entity=w.a, ticket=t, weight_kg=Decimal("26"))
    s.validate_baggage(b)
    b.save()
    assert b.excess_fee == Decimal("1800.00")                       # (26 − 20) × 300
    assert s.pay_baggage(b, w.manager, {}).sale_ref


def test_rg07_rg08_rg16_parcel_tracking_and_storage(w):
    crew(w)
    sender = contact(w.a, "Expéditeur")
    p = Parcel(entity=w.a, trip=w.trip, sender=sender, receiver_name="R", receiver_phone="6", origin=w.dla,
               destination=w.yde, description="Sac", weight_kg=Decimal("10"), declared_value=Decimal("50000"))
    s.validate_parcel(p)
    p.number = "COL-1"
    p.save()
    assert p.price == Decimal("4000.00") and len(p.pickup_code) == 6          # 1000 + 10×200 + 2 % of 50 000
    big = Parcel(entity=w.a, trip=w.trip, sender=sender, receiver_name="R", receiver_phone="6", origin=w.dla,
                 destination=w.yde, description="Moto", weight_kg=Decimal("25"))
    with pytest.raises(BusinessRuleError, match="RG07"):
        s.validate_parcel(big)
    go(w)
    trip_flow.run(w.trip, "arrive", actor=w.manager, data={"km": 250})
    with pytest.raises(BusinessRuleError, match="RG08"):
        parcel_flow.run(p, "deliver", actor=w.manager, data={"pickup_code": "x"})
    code = Parcel.objects.get(pk=p.pk).pickup_code
    with pytest.raises(BusinessRuleError, match="RG07"):                      # P26: paid before handover
        parcel_flow.run(p, "deliver", actor=w.manager, data={"pickup_code": code})
    s.invoice_parcel(Parcel.objects.get(pk=p.pk), w.manager, {})
    Parcel.objects.filter(pk=p.pk).update(arrived_at=timezone.now() - dt.timedelta(days=5))
    p = parcel_flow.run(Parcel.objects.get(pk=p.pk), "deliver", actor=w.manager, data={"pickup_code": code})
    assert p.status == "delivered" and p.storage_fee == Decimal("1000.00")     # (5 − 3) × 500
    assert list(ParcelEvent.objects.filter(parcel=p).values_list("status", flat=True)) == [
        "registered", "loaded", "arrived", "delivered"]
    assert Bus.objects.get(pk=w.bus.pk).mileage == 250


def test_rg15_station_cash(w):
    sell(w, w.dla, w.yde)
    sell(w, w.dla, w.eda)
    r = CashRemittance(entity=w.a, station=w.dla, day=timezone.localdate(), declared=Decimal("6000"))
    s.validate_remittance(r)
    r.save()
    assert (r.expected, r.gap) == (Decimal("7000"), Decimal("-1000"))
    with pytest.raises(BusinessRuleError, match="RG15"):
        remittance_flow.run(r, "validate", actor=w.manager)
    r = remittance_flow.run(r, "dispute", actor=w.manager, data={"reason": "Billet remboursé en espèces"})
    r = remittance_flow.run(r, "validate", actor=w.manager)
    assert r.status == "validated" and Ticket.objects.filter(remittance=r).count() == 2


def test_complaint_answer_and_incident_delay(w):
    c = Complaint(entity=w.a, kind="delay", customer_name="Paul", description="Deux heures de retard")
    s.validate_complaint(c)
    c.save()
    assert c.due_on == timezone.localdate() + dt.timedelta(days=7)
    with pytest.raises(BusinessRuleError, match="RG18"):
        complaint_flow.run(c, "answer", actor=w.manager)
    c = complaint_flow.run(c, "answer", actor=w.manager, data={"answer": "Bon de réduction", "compensation": "1000"})
    assert c.compensation == Decimal("1000")
    i = TripIncident(entity=w.a, trip=w.trip, kind="breakdown", occurred_at=timezone.now(), delay_minutes=45)
    s.validate_incident(i)
    i.save()
    assert Trip.objects.get(pk=w.trip.pk).delay_minutes == 45


def test_rg19_bus_to_garage_and_back(w):
    from modules.garage.models import RepairOrder

    Trip.objects.filter(pk=w.trip.pk).update(departure=timezone.now() + dt.timedelta(hours=3))
    with pytest.raises(BusinessRuleError, match="RG19"):
        bus_flow.run(w.bus, "maintenance", actor=w.manager, data={"reason": "Freins"})
    b = bus_flow.run(w.bus, "maintenance", actor=w.manager, data={"reason": "Freins", "force": True})
    order = RepairOrder.objects.get(number=b.garage_order_ref)
    with pytest.raises(BusinessRuleError, match="RG12"):
        s.validate_trip(Trip(entity=w.a, line=w.line, bus=b, departure=timezone.now() + dt.timedelta(days=9)))
    s.on_garage_delivered("garage.order.delivered", {"entity_id": w.a.pk, "number": order.number})
    assert Bus.objects.get(pk=w.bus.pk).status == "in_service"


def test_reports(w):
    crew(w)
    sell(w, w.dla, w.yde)
    TripExpense.objects.create(entity=w.a, trip=w.trip, kind="fuel", amount=Decimal("1500"))
    assert s.trip_result(w.trip)["result"] == Decimal("3500")
    start, end = timezone.now(), timezone.now() + dt.timedelta(days=5)
    assert s.load_factor(entity_id=w.a.pk, start=start, end=end)[0]["rate"] == 50.0
    day = timezone.localtime(w.trip.departure).date()
    assert s.driving_time(entity_id=w.a.pk, start=day, end=day)[0]["minutes"] == 240
    assert s.daily(w.a.pk)["holds"] == 0


def test_forbidden_transitions_and_rights(w):
    with pytest.raises(InvalidTransition):
        trip_flow.run(w.trip, "arrive", actor=w.manager)
    with pytest.raises(PermissionDenied):
        trip_flow.run(w.trip, "cancel", actor=w.nobody, data={"reason": "x"})


def test_api_isolation(w):
    r = w.api.post(f"/api/v1/passenger_transport/trips/{w.trip.pk}/sell", {
        "origin_id": w.dla.pk, "destination_id": w.yde.pk, "passenger_name": "API", "id_document": "P1"},
        format="json")
    assert r.status_code == 200 and r.json()["seat"] == 1
    url = f"/api/v1/passenger_transport/trips/{w.trip.pk}"
    assert w.api_nobody.post(f"{url}/sell", {}, format="json").status_code == 403
    assert w.api_nobody.post(f"{url}/hold", {}, format="json").status_code in (403, 404)
    assert w.api_b.get(url).status_code == 404
