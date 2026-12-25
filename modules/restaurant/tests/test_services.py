from decimal import Decimal

import pytest

from modules.restaurant import services as s
from modules.restaurant.models import Floor, MenuItem, RecipeLine, Table
from modules.stock import services as stock
from omni.sector import RuleError
from omni.sector_testing import shop_world, stock_in
from omni.sector_testing_pos import open_till

pytestmark = pytest.mark.django_db


def test_table_kitchen_cost_and_payment():
    w = shop_world()
    fish = w.product("Poisson (kg)", price="0", cost="3000")
    stock_in(w, fish, 10, cost=3000)
    dish = MenuItem.objects.create(entity=w.entity, product=w.product("Poisson braisé", price="5000",
                                                                       kind="service", cost=None))
    RecipeLine.objects.create(entity=w.entity, item=dish, ingredient=fish, quantity=Decimal("0.5"))
    assert s.food_cost(dish)["margin"] == Decimal("3500.00")
    t = Table.objects.create(entity=w.entity, floor=Floor.objects.create(entity=w.entity, name="Salle"), name="T1")
    o = s.open_order(entity=w.entity, table=t, covers=2)
    with pytest.raises(RuleError):
        s.open_order(entity=w.entity, table=t)
    line, = s.add_items(o, items=[{"item": dish, "quantity": 2}])
    assert s.send_to_kitchen(o) == 1 and stock.available(fish) == 9
    assert s.kitchen_queue(w.entity) == [line]
    line.refresh_from_db()
    s.mark_line(line, to="ready")
    with pytest.raises(RuleError):
        s.cancel_line(line, reason="")
    s.pay(o, session=open_till(w), payments=[{"method": "card", "amount": 10000}])
    t.refresh_from_db()
    assert o.state == "paid" and t.state == "free" and o.pos_order.total == Decimal("10000.00")
