import datetime as dt

import pytest
from django.core.exceptions import ValidationError
from django.test import Client

from addons.portal.forms import submit
from addons.rental_online import services as s
from modules.vehicle_rental.models import Reservation
from modules.vehicle_rental.tests.test_vehicle_rental import T0, w  # noqa: F401

pytestmark = pytest.mark.django_db


def test_offer_and_book(w, monkeypatch):  # noqa: F811
    monkeypatch.setattr(s, "is_enabled", lambda *a: True)
    start, end = T0 + dt.timedelta(days=2), T0 + dt.timedelta(days=5)
    off = s.offer(w.a.id, start, end)
    assert [o["category"] for o in off] == [w.eco.pk] and off[0]["days"] == 3
    monkeypatch.setattr("addons.rental_online.urls.is_enabled", lambda *a: True)
    r = Client().get(f"/api/v1/rental_online/{w.a.id}/offer", {"start": start.isoformat(), "end": end.isoformat()})
    assert r.status_code == 200 and r.json()["results"][0]["name"] == w.eco.name
    submit(s.FORM, w.customer, {"category": str(w.eco.pk), "start": start.isoformat(), "end": end.isoformat()})
    res = Reservation.objects.get(customer=w.customer)
    assert res.channel == "online" and res.status == "pending" and res.quoted_amount > 0
    with pytest.raises(ValidationError):
        submit(s.FORM, w.customer, {"category": str(w.eco.pk), "start": "2000-01-01T10:00", "end": "2000-01-02T10:00"})
    assert s.section(w.customer)[0]["rows"]
