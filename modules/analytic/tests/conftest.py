"""Shared fixture of the analytic tests: books of module 25 and two sections on the cost-centre axis."""
from __future__ import annotations

import datetime as dt

import pytest

from modules.accounting import services as acc
from modules.accounting.models import FiscalYear, Ledger
from modules.analytic import permissions as P
from modules.analytic import services as svc
from modules.analytic.defaults import install
from modules.analytic.models import Axis
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

D = dt.date(2026, 3, 10)
L = acc.LineIn


@pytest.fixture
def a(db):
    entity = EntityFactory(country="CM", currency="XAF")
    acc.install_defaults(entity_id=entity.id)
    ledger = Ledger.objects.get(entity=entity)
    if not FiscalYear.objects.filter(ledger=ledger, start=dt.date(2026, 1, 1)).exists():
        acc.open_fiscal_year(actor=None, ledger=ledger, start=dt.date(2026, 1, 1))
    install(entity.id)
    unit = UnitFactory(entity=entity)
    boss = holder(PositionFactory(unit=unit), *P.ALL)
    axis = Axis.objects.get(entity=entity, code="cost_centers")
    admin_ = svc.save_section(actor=boss, axis=axis, code="adm", name="Administration")
    tech = svc.save_section(actor=boss, axis=axis, code="tech", name="Services techniques")
    return type("A", (), {
        "entity": entity, "boss": boss, "axis": axis, "adm": admin_, "tech": tech,
        "clerk": holder(PositionFactory(unit=unit), P.VIEW, P.ALLOCATE),
        "reader": holder(PositionFactory(unit=unit), P.VIEW),
        "outsider": holder(PositionFactory(unit=UnitFactory(entity=EntityFactory())), *P.ALL)})


def post_rent(entity, amount="100000", account="622"):
    """An expense entry of the purchases journal, posted by the system."""
    return acc.post_entry(actor=None, entity_id=entity.id, journal_code="AC", date=D, label="Loyer bureaux",
                          lines=[L(account=account, debit=amount), L(account="401", credit=amount,
                                                                    partner_ref="F1", partner_name="SCI")])
