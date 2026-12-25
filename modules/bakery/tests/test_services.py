import datetime as dt

import pytest

from modules.bakery import services as s
from modules.bakery.models import ProductionOrder, Recipe, RecipeIngredient
from modules.stock import services as stock
from omni.sector import RuleError
from omni.sector_testing import shop_world, stock_in

pytestmark = pytest.mark.django_db


def test_production_lot_and_losses():
    w = shop_world()
    flour = w.product("Farine (kg)", cost="500")
    bread = w.product("Baguette", price="150")
    r = Recipe.objects.create(entity=w.entity, product=bread, name="Baguette", batch_yield=100, shelf_life_days=1)
    RecipeIngredient.objects.create(entity=w.entity, recipe=r, product=flour, quantity=25)
    today = dt.date.today()
    po = ProductionOrder.objects.create(entity=w.entity, recipe=r, date=today, batches=2)
    with pytest.raises(RuleError):
        s.produce(po)
    stock_in(w, flour, 60)
    po.state = "planned"
    s.produce(po)
    assert stock.available(bread) == 200 and stock.available(flour) == 10
    assert po.lot.expiry_date == today + dt.timedelta(days=1)
    s.record_loss(entity=w.entity, product=bread, quantity=20, reason="unsold", lot=po.lot)
    rep = s.daily_report(w.entity, today)[0]
    assert rep["produced"] == 200 and rep["lost"] == 20 and rep["loss_rate"] == 10
