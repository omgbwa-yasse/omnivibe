from decimal import Decimal

import pytest

from modules.pos import services as s
from modules.pos.models import PosRegister
from modules.stock import services as stock
from omni.sector import RuleError
from omni.sector_testing import shop_world, stock_in

pytestmark = pytest.mark.django_db


def test_checkout_moves_stock_invoices_and_closes():
    w = shop_world()
    p = w.product(price="1500")
    stock_in(w, p, 10)
    reg = PosRegister.objects.create(entity=w.entity, name="Caisse 1")
    sess = s.open_session(reg, opening_cash=10000)
    order = s.checkout(sess, lines=[{"product": p, "quantity": 2}], payments=[{"method": "cash", "amount": 5000}])
    assert order.total == Decimal("3000.00") and order.change == Decimal("2000.00")
    assert stock.available(p) == 8 and order.invoice.state == "paid"
    with pytest.raises(RuleError):          # RG02
        s.checkout(sess, lines=[{"product": p}], payments=[{"method": "card", "amount": 100}])
    with pytest.raises(RuleError):          # RG05 difference without reason
        s.close_session(sess, counted_cash=12000)
    sess.state = "open"
    s.close_session(sess, counted_cash=13000)
    assert sess.state == "closed" and sess.difference == 0
