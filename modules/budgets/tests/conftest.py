"""Shared fixture of the budget tests: books of module 25 and a budget with two expense lines and one income line."""
from __future__ import annotations

import datetime as dt

import pytest

from modules.accounting import services as acc
from modules.accounting.models import FiscalYear, Ledger
from modules.budgets import permissions as P
from modules.budgets import services as svc
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

D = dt.date(2026, 3, 10)


@pytest.fixture
def b(db):
    entity = EntityFactory(country="CM", currency="XAF")
    acc.install_defaults(entity_id=entity.id)
    ledger = Ledger.objects.get(entity=entity)
    if not FiscalYear.objects.filter(ledger=ledger, start=dt.date(2026, 1, 1)).exists():
        acc.open_fiscal_year(actor=None, ledger=ledger, start=dt.date(2026, 1, 1))
    unit = UnitFactory(entity=entity)
    officer = holder(PositionFactory(unit=unit), P.VIEW, P.PREPARE, P.COMMIT, P.TRANSFER)
    mayor = holder(PositionFactory(unit=unit), P.VIEW, P.VOTE, P.ADMIN)
    budget = svc.create_budget(actor=officer, entity_id=entity.id, name="Budget primitif 2026", year=2026)
    rent = svc.save_line(actor=officer, budget=budget, code="LOY", label="Loyers", account_prefix="622",
                         amount="1000000")
    supplies = svc.save_line(actor=officer, budget=budget, code="FOU", label="Fournitures", account_prefix="605",
                             amount="500000")
    fees = svc.save_line(actor=officer, budget=budget, code="REC", label="Droits de place", account_prefix="70",
                         amount="2000000", kind="income")
    return type("B", (), {"entity": entity, "officer": officer, "mayor": mayor, "budget": budget, "rent": rent,
                          "supplies": supplies, "fees": fees,
                          "outsider": holder(PositionFactory(unit=UnitFactory(entity=EntityFactory())), *P.ALL)})


def in_force(b):
    svc.submit(actor=b.officer, budget=b.budget)
    return svc.vote(actor=b.mayor, budget=b.budget, approve=True, reference="DEL-2026-001")
