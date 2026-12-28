"""maintenance_iot: token, readings through the module, one alert and one request per crossing."""
import pytest

from addons.maintenance_iot import services as s
from addons.maintenance_iot.models import Alert, Sensor
from modules.maintenance.models import MaintenanceRequest
from modules.maintenance.tests.conftest import plant  # noqa: F401
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


def test_readings_and_alert(plant):  # noqa: F811
    meter = plant.pump.meters.get()
    sensor = Sensor.objects.create(entity=plant.ent, name="Compteur pompe", meter=meter, owner=plant.manager,
                                   alert_above=100)
    token = s.rotate(sensor)["token"]
    api = APIClient()
    assert api.post("/api/v1/maintenance_iot/readings", {"value": 5}, format="json").status_code == 401
    r = api.post("/api/v1/maintenance_iot/readings", {"readings": [{"value": 50}, {"value": 120}, {"value": 130}]},
                 format="json", HTTP_X_SENSOR_TOKEN=token)
    assert r.status_code == 201 and r.json()["recorded"] == 3
    meter.refresh_from_db()
    assert meter.current_value == 130
    assert Alert.objects.count() == 1 and MaintenanceRequest.objects.filter(entity=plant.ent).count() == 1
    assert Alert.objects.get().request_number
