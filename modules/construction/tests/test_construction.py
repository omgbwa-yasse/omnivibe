"""Module 62: estimate → contract amount, progress statements (retention, advance), acceptance, materials."""
import datetime as dt
from decimal import Decimal

import pytest

from modules.construction import services as s
from modules.construction.models import Estimate, EstimateLine, ProgressStatement, Site, Subcontract, WorkUnit
from modules.construction.workflows import estimate_flow, site_flow, statement_flow, subcontract_flow
from modules.stock.services import available
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, product, stock_in, world


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("construction")
    w.client = contact(w.a, "Commune de Kribi")
    w.site = Site.objects.create(entity=w.a, code="CH01", name="École de Kribi", client=w.client,
                                 advance_amount=Decimal("1000000"))
    w.est = Estimate.objects.create(entity=w.a, site=w.site, title="DQE initial")
    m3 = WorkUnit.objects.get(entity=w.a, code="m3")
    m2 = WorkUnit.objects.get(entity=w.a, code="m2")
    w.concrete = EstimateLine.objects.create(entity=w.a, estimate=w.est, code="1.1", description="Béton",
                                             unit=m3, quantity=Decimal("100"), unit_price=Decimal("80000"))
    w.paint = EstimateLine.objects.create(entity=w.a, estimate=w.est, code="2.1", description="Peinture",
                                          unit=m2, quantity=Decimal("1000"), unit_price=Decimal("2000"))
    return w


def started(w):
    estimate_flow.run(w.est, "send", actor=w.manager)
    estimate_flow.run(w.est, "accept", actor=w.manager)
    return site_flow.run(w.site, "start", actor=w.manager)


def statement(w, day, progress):
    st = ProgressStatement.objects.create(entity=w.a, site=w.site, period_end=day)
    return s.set_progress(st, w.manager, {"progress": progress})


def test_contract_defaults(w):
    assert_contract("construction")
    assert_defaults_idempotent("construction", w.a)


def test_rg01_rg03_estimate_total_and_contract_amount(w):
    assert Estimate.objects.get(pk=w.est.pk).total == Decimal("10000000.00")
    with pytest.raises(Exception, match="RG03"):
        site_flow.run(w.site, "start", actor=w.manager)
    started(w)
    assert Site.objects.get(pk=w.site.pk).contract_amount == Decimal("10000000.00")
    with pytest.raises(Exception, match="RG02"):
        s.validate_line(EstimateLine.objects.get(pk=w.concrete.pk))


def test_rg05_to_rg08_two_statements(w):
    started(w)
    st1 = statement(w, dt.date(2026, 1, 31), {w.concrete.pk: "50"})              # 4 000 000
    assert (st1.period_amount, st1.retention, st1.advance_recovery, st1.net_untaxed) == (
        Decimal("4000000.00"), Decimal("200000.00"), Decimal("400000.00"), Decimal("3400000.00"))
    statement_flow.run(st1, "validate", actor=w.manager)
    st1 = statement_flow.run(st1, "invoice", actor=w.manager)
    assert st1.invoice.total == Decimal("4054500.00")                         # 3 400 000 + 19.25 %
    with pytest.raises(Exception, match="RG05"):                              # cannot go backwards
        statement(w, dt.date(2026, 2, 28), {w.concrete.pk: "40"})
    st2 = ProgressStatement.objects.get(site=w.site, period_end=dt.date(2026, 2, 28))
    st2 = s.set_progress(st2, w.manager, {"progress": {w.concrete.pk: "100", w.paint.pk: "500"}})
    assert st2.previous == Decimal("4000000.00") and st2.period_amount == Decimal("5000000.00")
    with pytest.raises(Exception, match="RG05"):                              # above estimate + 10 %
        s.set_progress(st2, w.manager, {"progress": {w.paint.pk: "1200"}})


def test_rg09_rg10_acceptance_and_retention_release(w):
    started(w)
    st = statement(w, dt.date(2026, 1, 31), {w.concrete.pk: "100", w.paint.pk: "1000"})
    statement_flow.run(st, "validate", actor=w.manager)
    statement_flow.run(st, "invoice", actor=w.manager)
    site = site_flow.run(w.site, "receive", actor=w.manager)
    assert site.guarantee_end == s.add_months(site.received_on, 12)
    with pytest.raises(Exception, match="RG10"):
        site_flow.run(site, "close", actor=w.manager)
    site = site_flow.run(site, "close", actor=w.manager, data={"on": site.guarantee_end.isoformat()})
    assert site.status == "closed"


def test_rg11_rg12_subcontract(w):
    sc = Subcontract.objects.create(entity=w.a, site=w.site, subcontractor=contact(w.a, "Elec SARL"),
                                    scope="Électricité", amount=Decimal("1000000"))
    with pytest.raises(Exception, match="RG11"):
        subcontract_flow.run(sc, "activate", actor=w.manager)
    Subcontract.objects.filter(pk=sc.pk).update(approved_by_client=True)
    sc = subcontract_flow.run(sc, "activate", actor=w.manager)
    s.pay_subcontractor(sc, w.manager, {"amount": "950000"})
    with pytest.raises(Exception, match="RG12"):                              # retention 5 % kept
        s.pay_subcontractor(sc, w.manager, {"amount": "1"})


def test_materials_from_stock_and_margin(w):
    started(w)
    cement = product(w.a, "Ciment 50 kg", price="6000", cost="5000")
    stock_in(w.a, cement, 100)
    s.issue_material(Site.objects.get(pk=w.site.pk), w.manager, {"product_id": str(cement.pk), "quantity": "40"})
    assert available(cement) == Decimal("60")
    assert s.site_margin(Site.objects.get(pk=w.site.pk))["materials"] == "200000.00"


def test_api_and_isolation(w):
    assert w.api.post(f"/api/v1/construction/estimates/{w.est.pk}/send", {}, format="json").json()["status"] == "sent"
    assert w.api_nobody.get("/api/v1/construction/sites").json()["total"] == 0
    assert w.api_b.get(f"/api/v1/construction/sites/{w.site.pk}").status_code == 404
