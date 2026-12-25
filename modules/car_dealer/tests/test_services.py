import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.car_dealer import services as s
from modules.car_dealer.models import TradeIn, Vehicle
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_trade_in_financing_and_sale():
    w = shop_world()
    car = Vehicle.objects.create(entity=w.entity, vin="VF1AAAAA123456789", make="Toyota", model="Corolla",
                                 year=2026, list_price=15000000, purchase_cost=12000000)
    c = w.contact()
    t0 = timezone.now() + dt.timedelta(days=1)
    s.book_test_drive(vehicle=car, customer=c, start=t0, end=t0 + dt.timedelta(hours=1), licence_number="CM123")
    with pytest.raises(RuleError):
        s.book_test_drive(vehicle=car, customer=c, start=t0, end=t0 + dt.timedelta(hours=1), licence_number="X")
    ti = TradeIn.objects.create(entity=w.entity, customer=c, vin="OLD00000000000001", make="Kia", model="Rio",
                                year=2015, mileage=150000, valuation=3000000)
    s.accept_trade_in(ti)
    assert ti.stock_vehicle.condition == "used"
    assert s.monthly_payment(1200, 12, 0) == Decimal("100.00")
    sale = s.reserve(vehicle=car, customer=c, trade_in=ti, down_payment=2000000, months=36, annual_rate=12)
    assert sale.monthly_payment == Decimal("332143.10")
    s.deliver(sale)
    car.refresh_from_db()
    assert car.state == "sold" and sale.invoice.balance == Decimal("12000000.00")
