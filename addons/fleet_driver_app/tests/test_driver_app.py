"""Offline driver app: the round of the day on the phone, a day replayed once with the phone's times."""
from __future__ import annotations

import datetime as dt

import pytest
from django.utils import timezone

from modules.fleet.models import Delivery, VehiclePosition
from modules.fleet.services import rounds as rnd
from modules.fleet.tests.conftest import api_as, co, english  # noqa: F401 — fixtures

pytestmark = pytest.mark.django_db
SIGN = ("data:image/png;base64,"
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


@pytest.fixture
def day(co):  # noqa: F811
    v = co.vehicle()
    co.driver(co.alice)
    d1, d2 = co.delivery("Boutique A"), co.delivery("Boutique B")
    from modules.fleet.models import Driver
    drv = Driver.objects.get(user=co.alice)
    r = rnd.create_round(actor=co.dispatcher, entity_id=co.ent.id, date=timezone.localdate(), vehicle_id=v.id,
                         driver_id=drv.id)
    rnd.add_deliveries(actor=co.dispatcher, round_=r, delivery_ids=[d1.id, d2.id], notify=False)
    co.v, co.r, co.d1, co.d2 = v, r, d1, d2
    return co


def ago(minutes):
    return (timezone.now() - dt.timedelta(minutes=minutes)).isoformat()


def test_snapshot_has_the_round_of_the_day(day):
    body = api_as(day.alice).get(f"/api/v1/offline/fleet/snapshot?entity={day.ent.id}").json()
    assert [r["number"] for r in body["rounds"]] == [day.r.number]
    assert len(body["rounds"][0]["stops"]) == 2
    other = api_as(day.bruno).get(f"/api/v1/offline/fleet/snapshot?entity={day.ent.id}").json()
    assert other["rounds"] == []


def test_offline_day_replayed_once_with_phone_times(day):
    ops = [
        {"id": "s1", "kind": "start", "at": ago(120), "data": {"round": str(day.r.id), "start_km": 10010}},
        {"id": "p1", "kind": "positions", "at": ago(100),
         "data": {"vehicle": str(day.v.id), "points": [{"latitude": 4.05, "longitude": 9.7, "at": ago(100)},
                                                      {"latitude": 4.06, "longitude": 9.71, "at": ago(95)}]}},
        {"id": "d1", "kind": "deliver", "at": ago(90),
         "data": {"delivery": str(day.d1.id), "received_by": "M. Ekwalla", "signature": SIGN}},
        {"id": "f2", "kind": "fail", "at": ago(60), "data": {"delivery": str(day.d2.id), "reason": "absent"}},
        {"id": "c1", "kind": "complete", "at": ago(10), "data": {"round": str(day.r.id), "end_km": 10060}},
    ]
    http = api_as(day.alice)
    res = http.post("/api/v1/offline/fleet/sync", {"entity": day.ent.id, "operations": ops}, format="json").json()
    assert [x["status"] for x in res["results"]] == ["applied"] * 5, res
    d1 = Delivery.objects.get(pk=day.d1.id)
    assert d1.status == "delivered" and d1.received_by == "M. Ekwalla"
    assert timezone.now() - d1.delivered_at > dt.timedelta(minutes=80)       # the phone's time is kept
    assert VehiclePosition.objects.filter(vehicle=day.v).count() == 2
    again = http.post("/api/v1/offline/fleet/sync", {"entity": day.ent.id, "operations": ops}, format="json").json()
    assert all(x.get("duplicate") for x in again["results"])
    assert VehiclePosition.objects.filter(vehicle=day.v).count() == 2


def test_another_driver_is_refused(day):
    co_driver = api_as(day.bruno)
    res = co_driver.post("/api/v1/offline/fleet/sync", {"entity": day.ent.id, "operations": [
        {"id": "x1", "kind": "start", "at": ago(5), "data": {"round": str(day.r.id), "start_km": 10010}}]},
        format="json").json()
    assert res["results"][0]["status"] == "refused"
