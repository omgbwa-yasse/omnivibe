"""Add-on purchases_stock: RG01–RG04."""
from decimal import Decimal

import pytest

from addons.purchases_stock import services as link
from modules.purchases import services as purchases
from modules.purchases.models import PurchaseOrder, SupplierPrice
from modules.stock import services as stock
from modules.stock.models import ReorderRule
from omni.core import settings as st
from omni.sector_testing import shop_world, stock_in
from omni.testing import UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def w():
    w = shop_world()
    w.wh = stock.default_warehouse(w.entity)
    w.riz, w.huile, w.sel = w.product("Riz"), w.product("Huile"), w.product("Sel")
    w.a, w.b = w.contact("Grossiste A", "company"), w.contact("Grossiste B", "company")
    for p, mn, mx in ((w.riz, 10, 50), (w.huile, 5, 20), (w.sel, 5, 10)):
        ReorderRule.objects.create(entity=w.entity, product=p, warehouse=w.wh, minimum=mn, maximum=mx)
    SupplierPrice.objects.create(entity=w.entity, supplier=w.a, product=w.riz, price=500, lead_days=10)
    SupplierPrice.objects.create(entity=w.entity, supplier=w.b, product=w.riz, price=520, lead_days=2,
                                 minimum_quantity=60)
    SupplierPrice.objects.create(entity=w.entity, supplier=w.b, product=w.huile, price=900)
    stock_in(w, w.riz, 4)
    stock_in(w, w.huile, 2)
    return w


def test_rg01_rg02_proposal_by_supplier(w):
    p = link.proposal(w.entity)
    by = {g["supplier"]: g for g in p["suppliers"]}
    assert by["Grossiste A"]["lines"][0]["quantity"] == "46" and by["Grossiste A"]["lines"][0]["unit_price"] == "500.00"
    assert by["Grossiste B"]["lines"][0]["product"] == "Huile" and by["Grossiste B"]["total"] == "16200.00"
    assert [r["product"] for r in p["without_supplier"]] == ["Sel"]
    st.set_setting(link.NAME, "supplier_choice", "lead_time", actor=UserFactory(is_superuser=True),
                   target_id=w.entity.pk)
    riz = next(r for g in link.proposal(w.entity)["suppliers"] for r in g["lines"] if r["product"] == "Riz")
    assert riz["quantity"] == "60"                                     # supplier B minimum quantity


def test_rg03_rg04_drafts_created_once_and_on_order_not_reordered(w):
    pos = link.create_orders(w.entity)
    assert len(pos) == 2 and all(po.state == "draft" and po.origin == "reassort" for po in pos)
    assert link.proposal(w.entity)["suppliers"] == []                  # drafts count as on order
    assert len(link.create_orders(w.entity)) == 2 and PurchaseOrder.objects.count() == 2   # drafts updated
    a = PurchaseOrder.objects.get(supplier=w.a)
    purchases.confirm_order(a)
    stock.move(entity=w.entity, product=w.riz, quantity=4, kind="issue")   # stock falls further
    assert link.proposal(w.entity)["suppliers"][0]["lines"][0]["quantity"] == "4"
    pos = link.create_orders(w.entity)
    assert PurchaseOrder.objects.filter(origin="reassort").count() == 3
    purchases.receive(a)
    assert stock.available(w.riz) == Decimal("46")


def test_p01_auto_draft_on_below_minimum(w, django_capture_on_commit_callbacks):
    st.set_setting(link.NAME, "auto_draft", True, actor=UserFactory(is_superuser=True), target_id=w.entity.pk)
    stock_in(w, w.huile, 10)                                            # 12, above minimum
    with django_capture_on_commit_callbacks(execute=True):
        stock.move(entity=w.entity, product=w.huile, quantity=9, kind="issue")   # 3 < 5
    po = PurchaseOrder.objects.get(origin="reassort")
    assert po.supplier == w.b and po.lines.get().quantity == Decimal("17")
