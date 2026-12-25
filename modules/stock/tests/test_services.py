import datetime as dt
from decimal import Decimal

import pytest

from modules.stock import services as s
from modules.stock.models import ReorderRule, Warehouse
from omni.sector import RuleError
from omni.sector_testing import shop_world, stock_in

pytestmark = pytest.mark.django_db


def test_moves_average_cost_and_negative_refused():
    w = shop_world()
    p = w.product()
    stock_in(w, p, 10, cost=100)
    stock_in(w, p, 10, cost=200)
    wh = s.default_warehouse(w.entity)
    assert s.available(p) == 20 and wh.quants.get().average_cost == Decimal("150.00")
    s.move(entity=w.entity, product=p, quantity=5, kind="issue")
    assert s.available(p) == 15
    with pytest.raises(RuleError):          # RG03
        s.move(entity=w.entity, product=p, quantity=50, kind="issue")


def test_transfer_expired_lot_reorder_and_inventory():
    w = shop_world()
    p = w.product()
    main = s.default_warehouse(w.entity)
    van = Warehouse.objects.create(entity=w.entity, code="van", name="Camion", kind="vehicle")
    lot = s.get_lot(w.entity, p, "L1", expiry_date=dt.date(2000, 1, 1))
    stock_in(w, p, 10, lot=lot)
    with pytest.raises(RuleError):          # RG05
        s.move(entity=w.entity, product=p, quantity=1, kind="issue", lot=lot)
    s.move(entity=w.entity, product=p, quantity=4, kind="transfer", source=main, destination=van, lot=lot)
    assert s.available(p, van) == 4
    ReorderRule.objects.create(entity=w.entity, product=p, warehouse=main, minimum=10, maximum=30)
    assert s.reorder_suggestions(w.entity)[0]["order"] == Decimal("24")
    inv = s.start_inventory(main)
    line = inv.lines.get()
    line.counted = 5
    line.save()
    s.validate_inventory(inv)
    assert s.available(p, main) == 5
