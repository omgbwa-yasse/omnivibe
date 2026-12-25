"""Flights: demo search and booking into the file, markup, supplier, cancellation, Amadeus answers (mocked)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal
from unittest import mock

import pytest
from django.core.exceptions import ValidationError

from addons.travel_gds import services as s
from addons.travel_gds.models import FlightOrder
from modules.travel_agency import services as travel
from modules.travel_agency.models import TravelBooking
from omni.core.settings import set_setting
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db):
    w = world("travel_agency")
    from omni.testing import UserFactory
    w.manager = UserFactory(is_superuser=True)
    from omni.testing import contact
    w.cust = contact(w.a, "Marie Ngo Bassa", kind="person")
    w.file = travel.open_file(customer=w.cust, destination="Paris", departure_date=dt.date(2027, 2, 10))
    return w


def test_demo_search_and_booking_go_into_the_file(w):
    x = s.search(w.manager, w.a.pk, {"file": w.file.pk, "origin": "dla", "destination": "CDG",
                                     "return": "2027-02-20"})
    assert x.offers and x.params["adults"] == 1 and x.offers[0]["summary"].startswith(x.offers[0]["segments"][0]
                                                                                      ["carrier"])
    supplier = __import__("omni.testing", fromlist=["contact"]).contact(w.a, "Consolidateur")
    set_setting("travel_gds", "supplier_id", supplier.pk, actor=w.manager, target_id=w.a.pk)
    o = s.book(w.manager, w.a.pk, {"search": x.pk, "offer": x.offers[0]["id"]})
    b = TravelBooking.objects.get(pk=o.booking_id)
    assert b.kind == "flight" and b.reference == o.pnr and b.supplier == supplier
    assert b.price == (b.cost * Decimal("1.08")).quantize(Decimal("1"))
    s.cancel(w.manager, w.a.pk, o.pk)
    assert not TravelBooking.objects.filter(pk=b.pk).exists() and FlightOrder.objects.get(pk=o.pk).status == \
        "cancelled"


def test_bad_route_closed_file_and_rights(w):
    with pytest.raises(ValidationError):
        s.search(w.manager, w.a.pk, {"file": w.file.pk, "origin": "Douala", "destination": "CDG"})
    with pytest.raises(Exception):  # noqa: B017 - omni PermissionDenied
        s.search(w.outsider, w.a.pk, {"file": w.file.pk, "origin": "DLA", "destination": "CDG"})
    x = s.search(w.manager, w.a.pk, {"file": w.file.pk, "origin": "DLA", "destination": "CDG"})
    w.file.state = "confirmed"
    w.file.save()
    with pytest.raises(ValidationError):
        s.book(w.manager, w.a.pk, {"search": x.pk, "offer": x.offers[0]["id"]})


def _resp(data, code=200):
    r = mock.Mock(status_code=code, content=b"1")
    r.json.return_value = data
    return r


def test_amadeus_offers_and_order_are_read(w, monkeypatch):
    monkeypatch.setenv("OMNI_AMADEUS_CLIENT_ID", "id")
    monkeypatch.setenv("OMNI_AMADEUS_CLIENT_SECRET", "secret")
    set_setting("travel_gds", "provider", "amadeus", actor=w.manager, target_id=w.a.pk)
    offer = {"id": "1", "validatingAirlineCodes": ["AF"], "numberOfBookableSeats": 4,
             "price": {"grandTotal": "612000", "currency": "XAF"},
             "itineraries": [{"segments": [{"carrierCode": "AF", "number": "947",
                                            "departure": {"iataCode": "DLA", "at": "2027-02-10T23:10:00"},
                                            "arrival": {"iataCode": "CDG", "at": "2027-02-11T06:00:00"}}]}]}
    from addons.travel_gds.providers import Amadeus
    Amadeus._tokens.clear()
    with mock.patch("addons.travel_gds.providers.requests.post", return_value=_resp({"access_token": "t"})), \
            mock.patch("addons.travel_gds.providers.requests.request",
                       return_value=_resp({"data": [offer], "dictionaries": {"carriers": {"AF": "AIR FRANCE"}}})):
        x = s.search(w.manager, w.a.pk, {"file": w.file.pk, "origin": "DLA", "destination": "CDG"})
    assert x.offers[0]["carrier"] == "Air France" and x.offers[0]["summary"].startswith("AF947 DLA → CDG")
    with pytest.raises(ValidationError):            # identity needed for a real booking
        s.book(w.manager, w.a.pk, {"search": x.pk, "offer": "1"})
    order = {"data": {"id": "eJzT", "associatedRecords": [{"reference": "QWE123"}],
                      "flightOffers": [{"price": {"grandTotal": "615000", "currency": "XAF"}}]}}
    with mock.patch("addons.travel_gds.providers.requests.request",
                    side_effect=[_resp({"data": {"flightOffers": [offer]}}), _resp(order)]) as req:
        o = s.book(w.manager, w.a.pk, {"search": x.pk, "offer": "1", f"birth_{w.cust.pk}": "1990-05-01",
                                        f"gender_{w.cust.pk}": "female"})
    body = req.call_args_list[1].kwargs["json"]["data"]["travelers"][0]
    assert o.pnr == "QWE123" and o.total == Decimal("615000") and body["name"]["lastName"] == "BASSA"
