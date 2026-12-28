"""Add-on budgets_control: prorata expected spending, variance levels, nightly alerts, profitability."""

import datetime as dt
from decimal import Decimal

import pytest

from addons.budgets_control import defaults
from addons.budgets_control import services as s
from addons.budgets_control.models import VarianceAlert
from addons.budgets_control.workflows import alert_flow
from modules.accounting import services as acc
from modules.budgets.tests.conftest import b, in_force  # noqa: F401
from omni.core.permissions import PermissionDenied
from omni.vertical_testing import holder, module_perms

ON = dt.date(2026, 3, 31)  # day 90 of 365


@pytest.fixture
def c(b):  # noqa: F811
    defaults.install(b.entity)
    in_force(b)
    acc.post_entry(
        actor=None,
        entity_id=b.entity.id,
        journal_code="AC",
        date=dt.date(2026, 3, 10),
        label="Loyer",
        lines=[
            acc.LineIn(account="622", debit=Decimal("400000")),
            acc.LineIn(account="401", credit=Decimal("400000"), partner_ref="F1", partner_name="SCI"),
        ],
    )
    return b


def test_rg01_rg02_rg03_variance(c):
    rows = {r["code"]: r for r in s.variance_report(actor=c.officer, budget=c.budget, on=ON)["rows"]}
    assert rows["LOY"]["expected"] == "246575.34" and rows["LOY"]["gap_percent"] == "62.2"
    assert rows["LOY"]["level"] == "Dépassement critique"
    assert rows["FOU"]["level"] is None  # nothing spent: under budget
    assert rows["REC"]["level"] == "Dépassement critique"  # income not collected
    with pytest.raises(PermissionDenied):
        s.variance_report(actor=c.outsider, budget=c.budget, on=ON)


def test_rg03_rg04_alerts_once_then_explained(c):
    assert s.run_controls(entity_id=c.entity.id, on=ON) == 2
    assert s.run_controls(entity_id=c.entity.id, on=ON) == 0
    alert = VarianceAlert.objects.filter(entity=c.entity).first()
    from omni.testing import PositionFactory, UnitFactory

    controller = holder(PositionFactory(unit=UnitFactory(entity=c.entity)), *module_perms("budgets_control"))
    with pytest.raises(Exception, match="RG04"):
        alert_flow.run(alert, "explain", actor=controller)
    done = alert_flow.run(alert, "explain", actor=controller, data={"explanation": "Avance de loyer de 2 trimestres"})
    assert done.status == "explained"


def test_rg05_profitability_by_product(c):
    from modules.sales import services as sales
    from omni.testing import contact
    from omni.vertical_testing import product

    item = product(c.entity, "Stylo", price="500", cost="300")
    inv = sales.create_invoice(
        entity=c.entity,
        customer=contact(c.entity, "École"),
        origin="test",
        actor=None,
        lines=[{"label": "Stylo", "quantity": 10, "unit_price": "500", "tax_rate": 0, "product": item}],
        post=True,
    )
    assert inv.state == "posted"
    out = s.profitability(
        actor=c.officer, entity_id=c.entity.id, start=dt.date(2020, 1, 1), end=dt.date(2100, 1, 1), by="product"
    )
    assert out["rows"][0] == {
        "name": "P0001 Stylo",
        "revenue": "5000.00",
        "cost": "3000.00",
        "margin": "2000.00",
        "rate": "40.0",
    }
