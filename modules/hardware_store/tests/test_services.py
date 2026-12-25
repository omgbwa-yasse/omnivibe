from decimal import Decimal

import pytest

from modules.hardware_store import services as s
from modules.hardware_store.models import CreditAccount, PriceTier, SaleUnit
from modules.stock import services as stock
from omni.sector import RuleError
from omni.sector_testing import shop_world, stock_in
from omni.sector_testing_pos import open_till

pytestmark = pytest.mark.django_db


def test_units_tiers_and_credit():
    w = shop_world()
    nails = w.product("Pointes (kg)", price="1500")
    stock_in(w, nails, 1000)
    carton = SaleUnit.objects.create(entity=w.entity, product=nails, name="carton", factor=25)
    PriceTier.objects.create(entity=w.entity, product=nails, min_quantity=50, unit_price=1200)
    assert s.line_for(nails, 1, carton)["unit_price"] == Decimal("1500.00")
    assert s.line_for(nails, 2, carton)["unit_price"] == Decimal("1200")
    c = w.contact("BTP SARL", "company")
    till = open_till(w)
    with pytest.raises(RuleError):
        s.sell(session=till, items=[{"product": nails, "quantity": 2, "unit": carton}], customer=c,
               payments=[{"method": "credit", "amount": 60000}])
    CreditAccount.objects.create(entity=w.entity, customer=c, limit=100000)
    s.sell(session=till, items=[{"product": nails, "quantity": 2, "unit": carton}], customer=c,
           payments=[{"method": "credit", "amount": 60000}])
    assert stock.available(nails) == 950 and s.outstanding(c)[0] == Decimal("60000.00")
    with pytest.raises(RuleError):
        s.sell(session=till, items=[{"product": nails, "quantity": 2, "unit": carton}], customer=c,
               payments=[{"method": "credit", "amount": 60000}])
    s.repay(customer=c, amount=60000)
    assert s.outstanding(c)[0] == 0
