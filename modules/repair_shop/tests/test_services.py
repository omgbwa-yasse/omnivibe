from decimal import Decimal

import pytest

from modules.repair_shop import services as s
from modules.stock import services as stock
from omni.core.errors import InvalidTransition
from omni.sector_testing import shop_world, stock_in

pytestmark = pytest.mark.django_db


def test_repair_cycle_and_warranty():
    w = shop_world()
    screen = w.product("Écran", price="25000")
    stock_in(w, screen, 3)
    c = w.contact()
    t = s.receive(customer=c, device_type="phone", brand="Tecno", serial_number="IMEI1", reported_issue="Écran cassé")
    s.diagnose(t, diagnosis="Écran à remplacer", labour=5000, parts=[{"product": screen}])
    with pytest.raises(InvalidTransition):
        s.repair(t)
    s.approve(t)
    s.repair(t)
    assert stock.available(screen) == 2
    s.deliver(t, amount_paid=30000)
    assert t.invoice.total == Decimal("30000.00") and t.invoice.state == "paid" and t.warranty_until
    t2 = s.receive(customer=c, device_type="phone", brand="Tecno", serial_number="IMEI1", reported_issue="Encore")
    assert t2.under_warranty_of == t
    s.diagnose(t2, diagnosis="Nappe", labour=5000, parts=[{"product": screen}])
    s.approve(t2)
    s.repair(t2)
    s.deliver(t2)
    assert t2.invoice.total == 0
