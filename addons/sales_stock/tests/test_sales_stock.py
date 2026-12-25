"""Add-on sales_stock: RG01–RG06."""
from decimal import Decimal

import pytest

from addons.sales_stock import services as link
from addons.sales_stock.models import StockIssue
from modules.sales import services as sales
from modules.stock import services as stock
from modules.stock.models import StockMove
from omni.sector_testing import shop_world, stock_in

pytestmark = pytest.mark.django_db


def invoice(w, lines, post=True):
    return sales.create_document(entity=w.entity, kind="invoice", customer=w.contact(), lines=lines, post=post)


def test_rg01_rg04_posted_invoice_issues_stocked_lines_once(django_capture_on_commit_callbacks):
    w = shop_world()
    p, svc = w.product("Ciment"), w.product("Livraison", kind="service")
    stock_in(w, p, 10, cost=100)
    with django_capture_on_commit_callbacks(execute=True):
        inv = invoice(w, [{"product": p, "label": "Ciment", "quantity": 4, "unit_price": 150},
                          {"product": svc, "label": "Livraison", "quantity": 1, "unit_price": 500}])
    row = StockIssue.objects.get(document=inv, kind="issue")
    assert row.state == "done" and row.moves == 1 and stock.available(p) == Decimal("6")
    m = StockMove.objects.get(kind="issue")
    assert m.reference == inv.number and m.quantity == 4
    link.issue(inv)                                                     # RG04
    assert stock.available(p) == Decimal("6")


def test_rg02_shortage_keeps_invoice_then_retry(django_capture_on_commit_callbacks):
    w = shop_world()
    p = w.product("Tôle")
    stock_in(w, p, 2)
    draft = invoice(w, [{"product": p, "label": "Tôle", "quantity": 5, "unit_price": 100}], post=False)
    assert link.availability(draft)[0]["short"] is True                 # RG06
    with django_capture_on_commit_callbacks(execute=True):
        sales.post_document(draft)
    draft.refresh_from_db()
    row = StockIssue.objects.get(document=draft)
    assert draft.state == "posted" and row.state == "failed" and "insuffisant" in row.error
    assert stock.available(p) == Decimal("2")                           # all or nothing
    stock_in(w, p, 10)
    assert link.retry_failed() == 1 and stock.available(p) == Decimal("7")


def test_rg03_rg05_cancel_returns_credit_note_moves_nothing(django_capture_on_commit_callbacks):
    w = shop_world()
    p = w.product("Sac")
    stock_in(w, p, 10, cost=100)
    with django_capture_on_commit_callbacks(execute=True):
        inv = invoice(w, [{"product": p, "label": "Sac", "quantity": 3, "unit_price": 150}])
    with django_capture_on_commit_callbacks(execute=True):
        sales.credit_note(inv, amount=100, reason="geste")
    assert stock.available(p) == Decimal("7")
    with django_capture_on_commit_callbacks(execute=True):
        sales.cancel(inv)
    assert stock.available(p) == Decimal("10")
    assert StockIssue.objects.get(document=inv, kind="return").state == "done"


def test_setting_off_and_api(django_capture_on_commit_callbacks):
    from omni.core import settings as st
    from omni.testing import UserFactory

    w = shop_world()
    p = w.product("Fer")
    stock_in(w, p, 10)
    st.set_setting(link.NAME, "issue_on_invoice", False, actor=UserFactory(is_superuser=True), target_id=w.entity.pk)
    with django_capture_on_commit_callbacks(execute=True):
        invoice(w, [{"product": p, "label": "Fer", "quantity": 1, "unit_price": 100}])
    assert stock.available(p) == Decimal("10") and not StockIssue.objects.exists()


def test_rg07_pos_and_field_invoices_not_issued_twice(django_capture_on_commit_callbacks):
    w = shop_world()
    p = w.product("Câble")
    stock_in(w, p, 10, cost=100)
    for origin in ("pos:T-0001", "field_service:INT-0001"):
        with django_capture_on_commit_callbacks(execute=True):
            doc = sales.create_document(entity=w.entity, kind="invoice", customer=w.contact(), origin=origin, post=True,
                                        lines=[{"product": p, "label": "Câble", "quantity": 2, "unit_price": 500}])
        assert StockIssue.objects.get(document=doc).state == "skipped"
    assert stock.available(p) == Decimal(10)
