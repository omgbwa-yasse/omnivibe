"""Module 108: prescription values, lens orders need a valid prescription, stock, insurer split, isolation."""
import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.optician import services as s
from modules.optician.models import EyePrescription, OpticalOrder, OrderLine
from modules.optician.workflows import order_flow
from modules.stock.services import available
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, product, stock_in, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("optician")
    w.cust = contact(w.a, "Luc Ndi", kind="person")
    w.ins = contact(w.a, "Assur Vue", kind="organization")
    w.frame = product(w.a, "Monture Ray", price="40000")
    stock_in(w.a, w.frame, 3)
    w.rx = EyePrescription.objects.create(entity=w.a, customer=w.cust, prescriber="Dr Oyono",
                                          date=timezone.localdate(), od_sphere=Decimal("-1.25"),
                                          og_sphere=Decimal("-1.50"))
    w.order = OpticalOrder.objects.create(entity=w.a, number="OPT-T-1", customer=w.cust, date=timezone.localdate())
    return w


def ln(w, **kw):
    x = OrderLine(entity=w.a, order=OpticalOrder.objects.get(pk=w.order.pk), **kw)
    s.validate_line(x)
    x.save()
    return x


def test_contract(w):
    assert_contract("optician")
    assert_defaults_idempotent("optician", w.a)


def test_rg01_values(w):
    bad = EyePrescription(entity=w.a, customer=w.cust, prescriber="x", date=timezone.localdate(),
                          od_sphere=Decimal("-1.30"))
    with pytest.raises(Exception, match="RG01"):
        s.validate_prescription(bad)
    bad.od_sphere, bad.od_cylinder = Decimal("-1.25"), Decimal("-0.50")
    with pytest.raises(Exception, match="RG01"):
        s.validate_prescription(bad)
    bad.od_axis = 90
    s.validate_prescription(bad)


def test_cycle_rg02_rg04_rg05_rg06(w):
    ln(w, kind="frame", product=w.frame, description="Monture Ray")
    ln(w, kind="lens", eye="both", description="Verres unifocaux", quantity=2, unit_price=Decimal("30000"))
    with pytest.raises(Exception, match="RG02"):
        order_flow.run(w.order, "order", actor=w.manager)
    OpticalOrder.objects.filter(pk=w.order.pk).update(prescription=w.rx, insurer=w.ins,
                                                      insurer_amount=Decimal("50000"))
    w.rx.date = timezone.localdate() - dt.timedelta(days=4 * 365)
    w.rx.save()
    with pytest.raises(Exception, match="RG02"):
        order_flow.run(w.order, "order", actor=w.manager)
    EyePrescription.objects.filter(pk=w.rx.pk).update(date=timezone.localdate())
    o = order_flow.run(w.order, "order", actor=w.manager)
    with pytest.raises(Exception, match="RG03"):
        ln(w, kind="service", description="x", unit_price=Decimal("1"))
    o = order_flow.run(order_flow.run(o, "receive", actor=w.manager), "deliver", actor=w.manager)
    assert available(w.frame) == Decimal("2") and o.total == Decimal("100000.00")
    assert o.invoice.customer_id == w.cust.pk


def test_api_isolation(w):
    assert w.api_nobody.get("/api/v1/optician/orders").json()["total"] == 0
    assert w.api_b.get(f"/api/v1/optician/orders/{w.order.pk}").status_code == 404
