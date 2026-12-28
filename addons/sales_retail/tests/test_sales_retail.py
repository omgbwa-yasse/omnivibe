"""Add-on sales_retail: packagings, counter sale by barcode, credit limit, pre-order with deposit, supplier return."""

from decimal import Decimal

import pytest

from addons.sales_retail import services as s
from addons.sales_retail.models import CustomerCredit, Packaging, Preorder, SupplierReturn
from addons.sales_retail.workflows import preorder_flow, return_flow
from modules.sales.models import SalesDocument
from modules.stock.services import available
from omni.testing import contact
from omni.vertical_testing import assert_contract, product, stock_in, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("sales_retail", extra=("sales.operate", "sales.view", "stock.view"))
    w.pen = product(w.a, "Stylo bleu", price="100", cost="60", barcode="3000000000017")
    stock_in(w.a, w.pen, 1000)
    w.box = Packaging(entity=w.a, product=w.pen, name="Boîte de 50", units=Decimal("50"), barcode="3000000000024")
    s.validate_packaging(w.box)
    w.box.save()
    w.client_ = contact(w.a, "Lycée de Bonabéri", kind="organization")
    return w


def test_contract(w):
    assert_contract("sales_retail")


def test_rg01_rg02_packaging_and_counter_sale(w):
    assert w.box.sale_price == Decimal("5000.00")
    Packaging.objects.filter(pk=w.box.pk).update(sale_price=Decimal("4500"))
    inv = s.quick_sale(
        actor=w.manager,
        entity=w.a,
        items=[{"code": "3000000000024", "quantity": 2}, {"code": "3000000000017", "quantity": 3}],
    )
    assert inv.total == Decimal("9300.00") and inv.state == "paid"
    assert sum(ln.quantity for ln in inv.lines.all()) == Decimal("103")
    with pytest.raises(Exception, match="RG02"):
        s.quick_sale(actor=w.manager, entity=w.a, items=[{"code": "inconnu"}])


def test_rg03_credit_limit(w):
    with pytest.raises(Exception, match="RG03"):
        s.quick_sale(
            actor=w.manager, entity=w.a, customer=w.client_, items=[{"product": w.pen, "quantity": 10}], paid=0
        )
    acc = CustomerCredit.objects.create(entity=w.a, customer=w.client_, limit=Decimal("5000"))
    s.quick_sale(actor=w.manager, entity=w.a, customer=w.client_, items=[{"product": w.pen, "quantity": 40}], paid=0)
    assert s.credit_situation(acc)["available"] == "1000.00"
    with pytest.raises(Exception, match="RG03"):
        s.quick_sale(
            actor=w.manager, entity=w.a, customer=w.client_, items=[{"product": w.pen, "quantity": 20}], paid=500
        )
    s.quick_sale(actor=w.manager, entity=w.a, customer=w.client_, items=[{"product": w.pen, "quantity": 20}], paid=1000)


def test_rg04_preorder_deposit_deducted(w):
    book = product(w.a, "Dictionnaire", price="15000", cost="10000")
    po = Preorder(entity=w.a, customer=w.client_, product=book, quantity=Decimal("2"), deposit=Decimal("40000"))
    with pytest.raises(Exception, match="RG04"):
        s.validate_preorder(po)
    po.deposit = Decimal("10000")
    s.validate_preorder(po)
    po.save()
    assert po.number.startswith("PRE-")
    stock_in(w.a, book, 2)
    po = preorder_flow.run(preorder_flow.run(po, "arrive", actor=w.manager), "deliver", actor=w.manager)
    inv = SalesDocument.objects.get(pk=po.invoice_id)
    assert inv.total == Decimal("30000.00") and inv.balance == Decimal("20000.00")


def test_rg05_supplier_return(w):
    r = SupplierReturn(entity=w.a, supplier=contact(w.a, "Bic Afrique"), product=w.pen, quantity=Decimal("100"))
    s.validate_return(r)
    r.save()
    assert r.unit_cost == Decimal("60")
    r = return_flow.run(r, "send", actor=w.manager)
    assert available(w.pen) == Decimal("900")
    with pytest.raises(Exception, match="RG05"):
        return_flow.run(r, "credit", actor=w.manager)
    assert return_flow.run(r, "credit", actor=w.manager, data={"credit_reference": "AV-77"}).status == "credited"


def test_api_sale(w):
    r = w.api.post(
        "/api/v1/sales_retail/sale",
        {"entity_id": w.a.pk, "items": [{"code": "3000000000017", "quantity": 1}]},
        format="json",
    )
    assert r.status_code == 201, r.content
    assert w.api_b.get("/api/v1/sales_retail/packagings").json()["total"] == 0
