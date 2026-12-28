import datetime as dt

import pytest
from django.utils import timezone

from addons.passenger_fleet import services as s
from addons.passenger_fleet.models import Link
from modules.fleet.models import VehicleType
from modules.fleet.services import usage, vehicles as veh
from modules.passenger_transport.models import Bus, Trip
from modules.passenger_transport.tests.test_transport import w  # noqa: F401
from omni.core.models import Grant
from omni.sector import RuleError

pytestmark = pytest.mark.django_db


def test_link_mileage_and_trip_guard(w, monkeypatch):  # noqa: F811
    from modules.fleet import defaults, permissions as FP
    monkeypatch.setattr("omni.core.activation.is_enabled", lambda *a, **k: True)
    defaults.install(w.a)
    for p in FP.ALL:
        Grant.objects.get_or_create(user=w.manager, entity=w.a, permission=p)
    vtype = VehicleType.objects.filter(entity=w.a).first()
    v = veh.create_vehicle(actor=w.manager, entity_id=w.a.id, plate="LT 1", type_id=vtype.id, odometer=1000)
    assert s.link_all(w.a.id) == 1
    usage.add_reading(actor=w.manager, vehicle=v, km=1500)
    w.bus.refresh_from_db()
    assert w.bus.mileage == 1500
    v.status = "unavailable"
    v.save(update_fields=["status"])
    with pytest.raises(RuleError, match="LT 1"):
        Trip.objects.create(entity=w.a, line=w.line, bus=w.bus, departure=timezone.now() + dt.timedelta(days=3))
    other = Bus.objects.create(entity=w.a, plate="LT-9", seats=10)
    with pytest.raises(RuleError):
        Link.objects.create(bus=other, vehicle=v)
