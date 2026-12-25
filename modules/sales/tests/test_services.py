from decimal import Decimal

import pytest

from modules.sales import services as s
from omni.sector import RuleError
from omni.sector_testing import shop_world

pytestmark = pytest.mark.django_db


def test_invoice_posted_numbered_and_paid():
    w = shop_world()
    inv = s.create_invoice(entity=w.entity, customer=w.contact(), lines=[
        {"label": "A", "quantity": 2, "unit_price": 1000, "tax_rate": "19.25"}])
    assert inv.state == "posted" and inv.number.startswith("FA-TST-")
    assert inv.untaxed == Decimal("2000.00") and inv.total == Decimal("2385.00")
    s.register_payment(inv, amount=385)
    assert inv.state == "partial"
    with pytest.raises(RuleError):          # RG03
        s.register_payment(inv, amount=5000)
    s.register_payment(inv, amount=2000)
    assert inv.state == "paid"


def test_rg01_rg05_credit_note():
    w = shop_world()
    with pytest.raises(RuleError):
        s.create_invoice(entity=w.entity, lines=[])
    inv = s.create_invoice(entity=w.entity, lines=[{"label": "A", "unit_price": 1000}])
    s.register_payment(inv, amount=500)
    with pytest.raises(RuleError):          # RG05
        s.cancel(inv)
    cn = s.credit_note(inv, amount=400, reason="geste")
    assert cn.kind == "credit_note" and cn.total == Decimal("400.00")
    with pytest.raises(RuleError):          # RG04
        s.credit_note(inv, amount=700)


def test_quote_accepted_becomes_invoice():
    w = shop_world()
    q = s.create_document(entity=w.entity, kind="quote", lines=[{"label": "Prestation", "unit_price": 50000}])
    inv = s.accept_quote(q)
    assert inv.kind == "invoice" and inv.source == q and inv.total == Decimal("50000.00")
