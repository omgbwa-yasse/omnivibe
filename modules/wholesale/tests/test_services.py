import datetime as dt
from decimal import Decimal

import pytest

from modules.stock import services as stock
from modules.stock.models import Warehouse
from modules.wholesale import services as s
from modules.wholesale.models import CustomerReturn, PriceList, PriceListItem, Route, SalesRep, Tour
from omni.sector import RuleError
from omni.sector_testing import shop_world, stock_in

pytestmark = pytest.mark.django_db


def test_tour_pricing_and_return():
    w = shop_world()
    soda = w.product("Casier soda", price="6000")
    stock_in(w, soda, 100)
    shopk = w.contact("Boutique Mvog", "company")
    pl = PriceList.objects.create(entity=w.entity, name="Détaillants")
    pl.customers.add(shopk)
    PriceListItem.objects.create(entity=w.entity, price_list=pl, product=soda, price=5500, min_quantity=10)
    assert s.price_for(shopk, soda, 5) == Decimal("6000") and s.price_for(shopk, soda, 10) == Decimal("5500")
    van = Warehouse.objects.create(entity=w.entity, code="van1", name="Camion 1", kind="vehicle")
    rep = SalesRep.objects.create(entity=w.entity, contact=w.contact("Paul"), commission_percent=2, van=van)
    tour = Tour.objects.create(entity=w.entity, route=Route.objects.create(entity=w.entity, name="Nord"), rep=rep,
                               date=dt.date.today())
    s.load_tour(tour, items=[{"product": soda, "quantity": 30}])
    inv = s.sell_on_tour(tour, customer=shopk, items=[{"product": soda, "quantity": 10}], cash=55000)
    assert inv.state == "paid" and stock.available(soda, van) == 20
    assert s.close_tour(tour)["commission"] == "1100.00" and stock.available(soda, van) == 0
    ret = CustomerReturn.objects.create(entity=w.entity, customer=shopk, invoice=inv, product=soda, quantity=12,
                                        reason="damaged")
    with pytest.raises(RuleError):
        s.process_return(ret)
    ret.state, ret.quantity = "pending", 2
    s.process_return(ret)
    assert ret.credit_note.total == Decimal("11000.00") and stock.available(soda) == 92
