from decimal import Decimal

import pytest

from modules.fuel_station import services as s
from modules.fuel_station.models import Pump, Tank
from modules.stock import services as stock
from modules.stock.models import Warehouse
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_shift_tank_delivery_dip():
    w = shop_world()
    fuel = w.product("Super", price="840")
    tank = Tank.objects.create(entity=w.entity, code="C1", product=fuel, capacity=10000, alert_level=1000,
                               warehouse=Warehouse.objects.create(entity=w.entity, code="c1", name="Cuve 1",
                                                                  kind="tank"))
    s.receive_delivery(tank=tank, volume=8000, unit_cost=700)
    with pytest.raises(RuleError):
        s.receive_delivery(tank=tank, volume=3000, unit_cost=700)
    pump = Pump.objects.create(entity=w.entity, code="P1", tank=tank)
    sh = s.open_shift(entity=w.entity, team="Équipe A", pumps=[pump])
    with pytest.raises(RuleError):
        s.open_shift(entity=w.entity, team="B", pumps=[pump])
    s.close_shift(sh, closing={pump.pk: 100}, cash_declared=83000)
    assert sh.amount_due == Decimal("84000.00") and sh.shortage == Decimal("-1000.00")
    assert stock.available(fuel, tank.warehouse) == 7900 and sh.invoice.balance == Decimal("1000.00")
    assert s.record_dip(tank=tank, measured_volume=7850).variance == -50
