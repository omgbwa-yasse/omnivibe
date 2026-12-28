import json

import pytest
from django.test import Client

from addons.rental_gps import services as s
from addons.rental_gps.models import Alert, Tracker
from modules.vehicle_rental.tests.test_vehicle_rental import w  # noqa: F401
from omni.core.settings import set_setting
from omni.testing import UserFactory

pytestmark = pytest.mark.django_db


def test_positions_and_alerts(w):  # noqa: F811
    t = Tracker.objects.create(entity=w.a, vehicle=w.car)
    token = s.rotate(t)["token"]
    root = UserFactory(is_superuser=True)
    set_setting("rental_gps", "zone_km", 50, actor=root, target_id=w.a.pk)
    c = Client()
    assert c.post("/api/v1/rental_gps/positions", "{}", content_type="application/json",
                  HTTP_X_TRACKER_TOKEN="bad").status_code == 401
    r = c.post("/api/v1/rental_gps/positions", json.dumps({"positions": [
        {"lat": 4.05, "lon": 9.70, "speed": 0},
        {"lat": 4.06, "lon": 9.71, "speed": 140},                     # speeding, not rented
        {"lat": 3.87, "lon": 11.52, "speed": 60}]}),                  # Yaoundé: out of zone
        content_type="application/json", HTTP_X_TRACKER_TOKEN=token)
    assert r.status_code == 201 and r.json()["recorded"] == 3
    kinds = set(Alert.objects.filter(tracker=t).values_list("kind", flat=True))
    assert kinds == {"speed", "zone", "unrented"}
    t.refresh_from_db()
    assert float(t.last_lat) == pytest.approx(3.87)
