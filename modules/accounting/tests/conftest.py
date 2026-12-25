"""Shared fixture of the accounting tests."""

from __future__ import annotations

import datetime as dt

import pytest

from modules.accounting import permissions as P
from modules.accounting import services as svc
from modules.accounting.models import FiscalYear, Journal, Ledger
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

L = svc.LineIn
D = dt.date(2026, 3, 10)


@pytest.fixture
def books(db):
    entity = EntityFactory(country="CM", currency="XAF", code="DLA")
    svc.install_defaults(entity_id=entity.id)
    ledger = Ledger.objects.get(entity=entity)
    if not FiscalYear.objects.filter(ledger=ledger, start=dt.date(2026, 1, 1)).exists():
        svc.open_fiscal_year(actor=None, ledger=ledger, start=dt.date(2026, 1, 1))
    unit = UnitFactory(entity=entity)
    return type("B", (), {
        "entity": entity, "ledger": ledger,
        "chief": holder(PositionFactory(unit=unit), *P.ALL),
        "clerk": holder(PositionFactory(unit=unit), P.VIEW, P.ENTER),
        "auditor": holder(PositionFactory(unit=unit), P.VIEW),
        "outsider": holder(PositionFactory(unit=UnitFactory(entity=EntityFactory())), *P.ALL),
        "journal": lambda code: Journal.objects.get(ledger=ledger, code=code)})
