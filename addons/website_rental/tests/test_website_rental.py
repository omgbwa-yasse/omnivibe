import datetime as dt

import pytest

from addons.rental_online import services as ro
from modules.vehicle_rental.models import Reservation
from modules.vehicle_rental.tests.test_vehicle_rental import T0, w  # noqa: F401
from modules.website.testing import online_site, post

pytestmark = pytest.mark.django_db


def test_quote_then_booking_from_the_site(w, monkeypatch):  # noqa: F811
    monkeypatch.setattr(ro, "is_enabled", lambda *a: True)
    start, end = T0 + dt.timedelta(days=2), T0 + dt.timedelta(days=5)
    q = {"start": start.strftime("%Y-%m-%dT%H:%M"), "end": end.strftime("%Y-%m-%dT%H:%M")}
    site, c = online_site(w.a, [{"type": "car_rental", "data": {"title": "Louer"}}])
    html = c.get(f"/api/v1/s/{site.slug}/", q).content.decode()
    assert w.eco.name in html and "3 jour(s)" in html
    r = post(c, site, "rent_car", {**q, "category": w.eco.pk, "name": "Awa", "phone": "690000001"})
    assert r.status_code in (200, 302, 303), r.content.decode()[-400:]
    assert Reservation.objects.get(customer__name="Awa").channel == "online"
