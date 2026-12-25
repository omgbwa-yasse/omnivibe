"""Liaison passenger_transport → portal: a seat held while paying, ticket issued online, full bus refused."""
import pytest
from django.test import Client

from addons.payments_mobile_money import services as mm
from addons.payments_mobile_money.models import MobileMoneyRequest
from modules.passenger_transport.models import SeatHold, Ticket
from modules.passenger_transport.tests.test_transport import w  # noqa: F401 — fixture

pytestmark = pytest.mark.django_db


def api(w, path, body=None):  # noqa: F811
    url = f"/api/v1/client_portal/{w.a.pk}{path}"
    return Client().post(url, body, content_type="application/json") if body is not None else Client().get(url)


def test_buy_a_trip_online(w):  # noqa: F811
    cat = api(w, "/shop/voyages").json()
    assert cat["items"][0]["subtitle"] == "Douala → Edéa → Yaoundé" and cat["items"][0]["left"] == 2
    t = str(w.trip.pk)
    assert [o["label"] for o in api(w, f"/shop/voyages/{t}/options/origin").json()["options"]] == ["Douala", "Edéa"]
    dest = api(w, f"/shop/voyages/{t}/options/destination?origin={w.eda.pk}").json()["options"]
    assert [o["label"] for o in dest] == ["Yaoundé"]
    body = {"item": t, "name": "Paul Etoa", "phone": "677001122", "origin": str(w.dla.pk),
            "destination": str(w.yde.pk)}
    r = api(w, "/shop/voyages", body)
    assert r.status_code == 422 and "identité" in r.content.decode()           # P10 identity required
    r = api(w, "/shop/voyages", {**body, "id_document": "CNI-778899"})
    assert r.status_code == 201, r.content
    order = r.json()
    assert order["amount"] == "5000.00" and SeatHold.objects.get().status == "held"
    url = api(w, f"/order/{order['token']}", {}).json()["url"]
    req = MobileMoneyRequest.objects.get(token=url.rsplit("/", 1)[-1])
    with w.capture(execute=True):
        mm.demo_answer(mm.start(req, phone="677001122", operator="mtn"), True)
    ticket = Ticket.objects.get()
    assert ticket.channel == "online" and ticket.passenger_name == "Paul Etoa" and ticket.id_document == "CNI-778899"
    done = api(w, f"/order/{order['token']}").json()
    assert done["status"] == "paid" and f"Billet {ticket.number}" in done["records"][0]["label"]


def test_full_bus_is_refused(w):  # noqa: F811
    body = {"item": str(w.trip.pk), "origin": str(w.dla.pk), "destination": str(w.yde.pk), "id_document": "X"}
    for i in range(2):
        assert api(w, "/shop/voyages", {**body, "name": f"V {i}", "phone": f"67700000{i}"}).status_code == 201
    r = api(w, "/shop/voyages", {**body, "name": "V 3", "phone": "677000009"})
    assert r.status_code == 422 and "complet" in r.content.decode()
