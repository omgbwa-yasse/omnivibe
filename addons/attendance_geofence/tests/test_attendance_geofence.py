"""attendance_geofence: RG01–RG03."""
import pytest

from addons.attendance_geofence.models import Attempt, Zone
from addons.attendance_geofence.services import distance_m
from modules.attendance.tests.conftest import company  # noqa: F401 — fixture reused
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db

# Akwa, Douala
LAT, LON = 4.0511, 9.7679


def test_geofenced_punch(company):  # noqa: F811
    assert 1100 < distance_m(LAT, LON, LAT + 0.01, LON) < 1120
    api = client(company.alice_user)
    assert api.post("/api/v1/attendance_geofence/punch", {"latitude": LAT, "longitude": LON},
                    format="json").status_code == 422  # no zone yet
    Zone.objects.create(entity=company.hq, name="Siège Akwa", latitude=LAT, longitude=LON, radius_m=100,
                        unit=company.finance)
    Zone.objects.create(entity=company.hq, name="Atelier", latitude=LAT + 0.002, longitude=LON, radius_m=50,
                        unit=company.tech)

    r = api.post("/api/v1/attendance_geofence/punch", {"latitude": LAT, "longitude": LON, "accuracy_m": 400},
                 format="json").json()
    assert r["result"] == "imprecise"
    r = api.post("/api/v1/attendance_geofence/punch", {"latitude": LAT + 0.003, "longitude": LON,
                                                         "accuracy_m": 20}, format="json").json()
    assert r["result"] == "outside" and r["zone"] == "Siège Akwa"  # the workshop is not her unit's zone
    r = api.post("/api/v1/attendance_geofence/punch", {"latitude": LAT + 0.0005, "longitude": LON,
                                                         "accuracy_m": 15}, format="json")
    assert r.status_code == 201 and r.json()["result"] == "accepted" and r.json()["punch_id"]
    assert Attempt.objects.filter(employee=company.alice).count() == 3
