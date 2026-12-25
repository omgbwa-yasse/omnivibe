import pytest

from modules.purchases import services as s
from modules.stock import services as stock
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_partial_then_full_reception():
    w = shop_world()
    p = w.product()
    po = s.create_order(entity=w.entity, supplier=w.contact("Fournisseur", "company"),
                        lines=[{"product": p, "quantity": 10, "unit_price": 500}], confirm=True)
    line = po.lines.get()
    s.receive(po, quantities={str(line.pk): 4})
    assert po.state == "partial" and stock.available(p) == 4
    with pytest.raises(RuleError):
        s.receive(po, quantities={str(line.pk): 7})
    s.receive(po)
    assert po.state == "received" and stock.available(p) == 10
