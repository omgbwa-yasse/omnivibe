"""Module 93 v0.2: pricing (distance, zones, service level, weight), nearest courier with load, parallel and cash
limits, documents, delivery code and proof, several stops, cash on delivery via module 28, remittances, routes,
incidents, ratings, payouts, anonymization."""

import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.courier import services as s
from modules.courier.models import (
    CashRemittance,
    Courier,
    CourierDocument,
    CourierOrder,
    CourierPayout,
    Incident,
    IncidentType,
    Merchant,
    MerchantPayout,
    Rating,
    Route,
    ServiceLevel,
    Stop,
    Zone,
    ZoneFare,
)
from modules.courier.workflows import (
    courier_flow,
    incident_flow,
    order_flow,
    remittance_flow,
    route_flow,
)
from modules.payments.models import Payment
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world

D = Decimal
AKWA = (D("4.0511"), D("9.7679"))
BONAPRISO = (D("4.0300"), D("9.6950"))


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("courier", "payments")
    w.near = Courier.objects.create(entity=w.a, name="Proche", phone="1", user=w.manager, vehicle="bike")
    w.far = Courier.objects.create(entity=w.a, name="Loin", phone="2", vehicle="bike")
    for c, pos in ((w.near, AKWA), (w.far, (D("4.2"), D("9.9")))):
        courier_flow.run(c, "start_shift", actor=w.manager)
        Courier.objects.filter(pk=c.pk).update(lat=pos[0], lng=pos[1])
    w.customer = contact(w.a, "Boutique Akwa")
    return w


def order(w, cod="0", **kw):
    o = CourierOrder(
        entity=w.a,
        customer=w.customer,
        pickup_address="Akwa",
        pickup_lat=AKWA[0],
        pickup_lng=AKWA[1],
        dropoff_address="Bonapriso",
        dropoff_lat=BONAPRISO[0],
        dropoff_lng=BONAPRISO[1],
        recipient_name="Client",
        recipient_phone="6",
        cod_amount=D(cod),
        number=kw.pop("number", "CRS-T"),
        **kw,
    )
    s.validate_order(o)
    o.save()
    return o


def deliver(w, o, **data):
    o = order_flow.run(o, "pickup", actor=w.manager) if o.status == "assigned" else o
    return order_flow.run(
        o, "deliver", actor=w.manager, data={"code": CourierOrder.objects.get(pk=o.pk).delivery_code, **data}
    )


def test_contract_defaults(w):
    assert_contract("courier")
    assert_defaults_idempotent("courier", w.a)


def test_rg01_price_from_distance_level_and_weight(w):
    o = order(w)
    assert D("10") < o.distance_km < D("11")  # ≈ 8.4 km × 1.3
    assert o.price == (500 + o.distance_km * 150).quantize(D("1"), "ROUND_HALF_UP")
    express = ServiceLevel.objects.get(entity=w.a, code="express")
    heavy = order(w, service_level=express, weight_kg=D("8"))
    assert heavy.price == ((500 + heavy.distance_km * 150) * D("1.5") + 3 * 100).quantize(D("1"), "ROUND_HALF_UP")


def test_rg01_zone_fare(w):
    za = Zone.objects.create(entity=w.a, code="AKWA", name="Akwa", lat=AKWA[0], lng=AKWA[1], radius_km=2)
    zb = Zone.objects.create(entity=w.a, code="BONA", name="Bonapriso", lat=BONAPRISO[0], lng=BONAPRISO[1], radius_km=2)
    ZoneFare.objects.create(entity=w.a, from_zone=zb, to_zone=za, price=D("1500"))
    o = order(w)
    assert (o.pickup_zone, o.dropoff_zone, o.price) == (za, zb, D("1500"))


def test_rg02_rg03_nearest_courier_and_limit(w):
    o = order_flow.run(order(w), "assign", actor=w.manager)
    assert o.courier_id == w.near.pk
    order_flow.run(order(w), "assign", actor=w.manager)
    with pytest.raises(Exception, match="RG02"):  # near is full (2), far is outside 5 km
        order_flow.run(order(w), "assign", actor=w.manager)


def test_rg02_vehicle_load(w):
    with pytest.raises(Exception, match="RG02"):  # 15 kg on a bicycle (10 kg)
        order_flow.run(order(w, weight_kg=D("15")), "assign", actor=w.manager)


def test_rg04_rg05_delivery_code_and_cod_rg10_remittance(w):
    o = order_flow.run(order(w, cod="15000"), "assign", actor=w.manager)
    o = order_flow.run(o, "pickup", actor=w.manager)
    with pytest.raises(Exception, match="RG04"):
        order_flow.run(o, "deliver", actor=w.manager, data={"code": "xxxx"})
    o = deliver(w, o, delivered_to="Mme Ngo")
    assert o.delivered_to == "Mme Ngo" and o.events.filter(code="delivered").exists()
    p = Payment.objects.get(number=o.payment_number)
    assert p.status == "confirmed" and p.amount == D("15000") and p.source == "courier"
    assert s.cash_to_remit(entity_id=w.a.pk)[0]["amount"] == D("15000")
    assert s.remit(w.near, w.manager, {}) == {"orders": 1}
    assert s.cash_to_remit(entity_id=w.a.pk) == []
    assert CashRemittance.objects.get().status == "validated"


def test_rg10_disputed_remittance(w):
    deliver(w, order_flow.run(order(w, cod="10000"), "assign", actor=w.manager))
    r = s.remit(w.near, w.manager, {"received": "8000"})
    assert r["disputed"] == "-2000"
    rem = CashRemittance.objects.get()
    assert rem.status == "disputed" and s.cash_held(w.near) == D("10000")
    remittance_flow.run(rem, "validate", actor=w.manager, data={"reason": "Retenue sur rémunération"})
    assert s.cash_held(w.near) == 0


def test_rg09_cash_limit(w):
    Courier.objects.filter(pk=w.near.pk).update(cash_limit=D("20000"))
    deliver(w, order_flow.run(order(w, cod="15000"), "assign", actor=w.manager))
    with pytest.raises(Exception, match="RG09"):
        order_flow.run(order(w, cod="10000"), "assign", actor=w.manager, data={"courier_id": w.near.pk})


def test_rg08_stops(w):
    o = order(w)
    before = o.distance_km
    Stop.objects.create(
        entity=w.a, order=o, sequence=1, address="Deido", lat=D("4.06"), lng=D("9.71"), cod_amount=D("5000")
    )
    o.refresh_from_db()
    assert o.distance_km > before
    o = order_flow.run(o, "assign", actor=w.manager)
    o = order_flow.run(o, "pickup", actor=w.manager)
    with pytest.raises(Exception, match="RG08"):
        order_flow.run(o, "deliver", actor=w.manager, data={"code": CourierOrder.objects.get(pk=o.pk).delivery_code})
    s.complete_stop(o.stops.get(), w.manager, {})
    o = deliver(w, CourierOrder.objects.get(pk=o.pk))
    assert o.cod_amount == D("5000")


def test_rg06_failed_fee_rg17_events_and_live_tracking(w):
    o = order_flow.run(order(w), "assign", actor=w.manager)
    s.ping(Courier.objects.get(pk=w.near.pk), w.manager, {"lat": "4.045", "lng": "9.75"})
    assert s.live(CourierOrder.objects.get(pk=o.pk))["km_left"] < 3
    price = o.price
    Incident.objects.create(
        entity=w.a, order=o, type=IncidentType.objects.get(entity=w.a, code="absent"), at=timezone.now()
    )
    o = order_flow.run(o, "fail", actor=w.manager, data={"reason": "Absent"})
    assert o.price == (price / 2).quantize(D("1"))
    assert [e["event"] for e in s.live(o)["events"]] == ["assigned", "incident", "failed"]
    inc = Incident.objects.get()
    with pytest.raises(Exception, match="RG06"):
        incident_flow.run(inc, "resolve", actor=w.manager)
    incident_flow.run(inc, "resolve", actor=w.manager, data={"resolution": "Retour à l'expéditeur"})
    with pytest.raises(Exception, match="RG07"):
        s.ping(w.far, w.manager, {"lat": "1", "lng": "1"})


def test_rg14_expired_document_blocks_shift(w):
    courier_flow.run(w.far, "end_shift", actor=w.manager)
    CourierDocument.objects.create(
        entity=w.a, courier=w.far, kind="identity", expires_on=timezone.localdate() - dt.timedelta(days=1)
    )
    with pytest.raises(Exception, match="RG14"):
        courier_flow.run(Courier.objects.get(pk=w.far.pk), "start_shift", actor=w.manager)


def test_rg15_route(w):
    r = Route.objects.create(entity=w.a, number="TRN-1", courier=w.near, date=timezone.localdate())
    for n in range(3):  # beyond the parallel limit: a planned round
        order(w, route=r, number=f"CRS-{n}")
    route_flow.run(r, "start", actor=w.manager)
    assert CourierOrder.objects.filter(route=r, status="assigned", courier=w.near).count() == 3
    assert sorted(CourierOrder.objects.filter(route=r).values_list("sequence", flat=True)) == [1, 2, 3]
    with pytest.raises(Exception, match="RG15"):
        route_flow.run(Route.objects.get(pk=r.pk), "close", actor=w.manager)


def test_rg11_rg12_payouts_and_rg16_rating(w):
    shop = Merchant.objects.create(entity=w.a, contact=w.customer, cod_fee_rate=D("2"))
    Courier.objects.filter(pk=w.near.pk).update(commission_rate=D("10"))
    o = deliver(w, order_flow.run(order(w, cod="20000", merchant=shop), "assign", actor=w.manager))
    today = timezone.localdate()
    mp = MerchantPayout(entity=w.a, merchant=shop, start=today, end=today)
    with pytest.raises(Exception, match="RG12"):  # cash not remitted yet
        s.validate_merchant_payout(mp)
    s.remit(Courier.objects.get(pk=w.near.pk), w.manager, {})
    s.validate_merchant_payout(mp)
    assert mp.net == D("20000") - o.price - D("400")
    cp = CourierPayout(entity=w.a, courier=Courier.objects.get(pk=w.near.pk), start=today, end=today)
    s.validate_courier_payout(cp)
    assert cp.deliveries == 1 and cp.amount == (300 + o.price * D("0.1")).quantize(D("1"), "ROUND_HALF_UP")
    with pytest.raises(Exception, match="RG16"):
        s.validate_rating(Rating(entity=w.a, order=o, score=6))
    s.validate_rating(Rating(entity=w.a, order=o, score=5))


def test_rg18_anonymize(w):
    o = deliver(w, order_flow.run(order(w), "assign", actor=w.manager))
    assert s.anonymize(on=timezone.now() + dt.timedelta(days=200)) == 1
    o.refresh_from_db()
    assert o.recipient_phone == ""


def test_api_isolation(w):
    assert w.api_nobody.get("/api/v1/courier/orders").json()["total"] == 0
    assert w.api_b.get(f"/api/v1/courier/couriers/{w.near.pk}").status_code == 404
