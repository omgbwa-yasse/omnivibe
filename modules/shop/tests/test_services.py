import datetime as dt
from decimal import Decimal

import pytest

from modules.shop import services as s
from modules.shop.models import Promotion
from modules.stock import services as stock
from omni.sector import RuleError
from omni.sector_testing import shop_world, stock_in
from omni.sector_testing_pos import open_till

pytestmark = pytest.mark.django_db


def test_variants_promotions_loyalty():
    w = shop_world()
    shirt = w.product("Chemise", price="10000")
    v = s.create_variant(template=shirt, attributes={"Taille": "M"}, price_extra=500)
    assert v.product.sale_price == Decimal("10500")
    with pytest.raises(RuleError):
        s.create_variant(template=shirt, attributes={"Taille": "M"})
    stock_in(w, v.product, 5)
    promo = Promotion.objects.create(entity=w.entity, name="Soldes", percent=20, start_date=dt.date(2000, 1, 1),
                                     end_date=dt.date(2100, 1, 1))
    promo.products.add(shirt)
    assert s.best_discount(v.product, 1) == 20
    c = w.contact()
    till = open_till(w)
    order = s.sell(session=till, items=[{"product": v.product, "quantity": 2}], customer=c,
                   payments=[{"method": "cash", "amount": 20000}])
    assert order.total == Decimal("16800.00") and stock.available(v.product) == 3
    with pytest.raises(RuleError):
        s.sell(session=till, items=[{"product": v.product}], customer=c, redeem_points=999,
               payments=[{"method": "cash", "amount": 9000}])
