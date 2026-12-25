"""Shared fixture of the fixed-asset tests: books of module 25 (2026 and 2027 open) and the delivered categories."""
from __future__ import annotations

import datetime as dt

import pytest

from modules.accounting import services as acc
from modules.accounting.models import FiscalYear, Ledger
from modules.fixed_assets import permissions as P
from modules.fixed_assets.defaults import install
from modules.fixed_assets.models import Category
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder


@pytest.fixture
def f(db):
    entity = EntityFactory(country="CM", currency="XAF")
    acc.install_defaults(entity_id=entity.id)
    ledger = Ledger.objects.get(entity=entity)
    for year in (2026, 2027, 2028):
        if not FiscalYear.objects.filter(ledger=ledger, start=dt.date(year, 1, 1)).exists():
            acc.open_fiscal_year(actor=None, ledger=ledger, start=dt.date(year, 1, 1))
    install(entity.id)
    unit = UnitFactory(entity=entity)
    boss = holder(PositionFactory(unit=unit), *P.ALL)
    return type("F", (), {"entity": entity, "boss": boss, "office": Category.objects.get(entity=entity, code="office"),
                          "outsider": holder(PositionFactory(unit=UnitFactory(entity=EntityFactory())), *P.ALL)})
