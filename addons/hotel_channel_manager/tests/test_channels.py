"""Channel manager: availability pushed, bookings in (new, modified, cancelled, overbooking), Channex, webhook."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal
from unittest import mock

import pytest
from django.test import Client
from django.utils import timezone
from rest_framework.test import APIClient

from addons.hotel_channel_manager import services as s
from addons.hotel_channel_manager.models import ChannelBooking, ChannelMapping
from modules.hotel import services as hotel
from modules.hotel.models import Reservation, Room, RoomType
from omni.core.settings import set_setting
from omni.sector_testing import shop_world
from omni.testing import UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def h():
    w = shop_world()
    w.rt = RoomType.objects.create(entity=w.entity, code="dbl", name="Double", capacity=2, nightly_rate=40000)
    for n in ("101", "102"):
        Room.objects.create(entity=w.entity, number=n, room_type=w.rt)
    w.boss = UserFactory(is_superuser=True)
    w.m = s.save_mapping(w.boss, w.entity.pk, {"room_type": w.rt.pk, "external_room": "RT-DBL",
                                                "external_rate": "RP-STD", "markup": "15"})
    return w


def booking(n, arrival, nights=2, status="new", **kw):
    return {"channel": "booking", "external_id": f"BK{n}", "status": status, "room": "RT-DBL",
            "arrival": arrival.isoformat(), "departure": (arrival + dt.timedelta(days=nights)).isoformat(),
            "adults": 2, "total": "92000", "guest": {"name": "Awa Booking", "email": "awa@example.org"}, **kw}


def test_ari_counts_free_rooms_and_adds_the_markup(h):
    today = timezone.localdate()
    hotel.reserve(guest=h.contact("X"), room_type=h.rt, arrival=today, departure=today + dt.timedelta(days=1))
    items = s.ari(h.m, today, 3)
    assert [i["availability"] for i in items] == [1, 2, 2] and items[0]["rate"] == "46000"
    assert s.push(h.entity.pk) == 1
    h.m.refresh_from_db()
    assert not h.m.dirty and h.m.pushed_at


def test_bookings_new_modified_cancelled_and_overbooking(h):
    d = timezone.localdate() + dt.timedelta(days=10)
    cb = s.receive(h.entity.pk, booking(1, d))
    assert cb.status == "created" and cb.reservation.channel == "ota" and cb.reservation.rate == Decimal("46000")
    assert s.receive(h.entity.pk, booking(1, d)).reservation_id     # same booking again: no duplicate stay
    first = cb.reservation
    cb = s.receive(h.entity.pk, booking(1, d + dt.timedelta(days=1)))
    first.refresh_from_db()
    assert cb.status == "modified" and first.state == "cancelled" and cb.reservation.arrival == d + dt.timedelta(days=1)
    s.receive(h.entity.pk, booking(2, d + dt.timedelta(days=1)))
    over = s.receive(h.entity.pk, booking(3, d + dt.timedelta(days=1)))
    assert over.status == "refused" and "disponible" in over.error
    gone = s.receive(h.entity.pk, booking(1, d, status="cancelled"))
    assert gone.status == "cancelled" and gone.reservation.state == "cancelled"
    assert Reservation.objects.filter(state="confirmed").count() == 1
    assert ChannelMapping.objects.get().dirty


def test_channex_push_and_feed(h, monkeypatch):
    monkeypatch.setenv("OMNI_CHANNEX_API_KEY", "k")
    set_setting("hotel_channel_manager", "provider", "channex", actor=h.boss, target_id=h.entity.pk)
    set_setting("hotel_channel_manager", "property_id", "PROP-1", actor=h.boss, target_id=h.entity.pk)
    set_setting("hotel_channel_manager", "days_ahead", 7, actor=h.boss, target_id=h.entity.pk)
    d = timezone.localdate() + dt.timedelta(days=5)
    calls = []

    def req(method, url, **kw):
        calls.append((method, url.rsplit("/v1", 1)[1]))
        body = {}
        if "feed" in url:
            body = {"data": [{"id": "rev-1", "attributes": {
                "ota_name": "Expedia", "ota_reservation_code": "EXP-77", "status": "new", "arrival_date": d.isoformat(),
                "departure_date": (d + dt.timedelta(days=1)).isoformat(), "amount": "50000",
                "customer": {"name": "Jo", "surname": "Expedia", "mail": "jo@example.org"},
                "rooms": [{"room_type_id": "RT-DBL", "occupancy": {"adults": 1}}]}}]}
        return mock.Mock(status_code=200, content=b"{}", json=lambda: body)
    with mock.patch("addons.hotel_channel_manager.providers.requests.request", req):
        out = s.run_sync(h.boss, h.entity.pk)
    assert out["bookings"] == 1
    cb = ChannelBooking.objects.get()
    assert cb.channel == "expedia" and cb.status == "created" and cb.reservation.guest.name == "Jo Expedia"
    paths = [p for _, p in calls]
    assert "/booking_revisions/rev-1/ack" in paths and "/availability" in paths and "/restrictions" in paths


def test_webhook_needs_the_secret_and_api_rights(h, monkeypatch):
    monkeypatch.setenv("OMNI_CHANNEX_WEBHOOK_SECRET", "s3cret")
    web = Client()
    assert web.post(f"/api/v1/hotel_channel_manager/webhook/{h.entity.pk}").status_code == 403
    r = web.post(f"/api/v1/hotel_channel_manager/webhook/{h.entity.pk}", HTTP_X_OMNI_SECRET="s3cret")
    assert r.status_code == 200
    http = APIClient()
    http.force_authenticate(h.boss)
    r = http.post("/api/v1/hotel_channel_manager/simulate", {"entity": h.entity.pk, "channel": "expedia"}, format="json")  # noqa: E501
    assert r.status_code == 200 and r.json()["status"] == "created"
    ov = http.get(f"/api/v1/hotel_channel_manager/overview?entity={h.entity.pk}").json()
    assert ov["types"][0]["mapping"]["online_rate"] == "46000" and ov["bookings"][0]["channel"] == "Expedia"
    other = APIClient()
    other.force_authenticate(UserFactory())
    assert other.post("/api/v1/hotel_channel_manager/sync", {"entity": h.entity.pk}, format="json").status_code == 403
