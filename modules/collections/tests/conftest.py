"""Shared fixture of the collection tests: books of module 25 with customer invoices and the default scenario."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest

from modules.accounting import services as acc
from modules.accounting.models import FiscalYear, Ledger
from modules.collections import permissions as P
from modules.collections.defaults import install
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

L = acc.LineIn


@pytest.fixture
def c(db):
    entity = EntityFactory(country="CM", currency="XAF")
    acc.install_defaults(entity_id=entity.id)
    ledger = Ledger.objects.get(entity=entity)
    if not FiscalYear.objects.filter(ledger=ledger, start=dt.date(2026, 1, 1)).exists():
        acc.open_fiscal_year(actor=None, ledger=ledger, start=dt.date(2026, 1, 1))
    install(entity.id)
    unit = UnitFactory(entity=entity)
    collector = holder(PositionFactory(unit=unit), P.VIEW, P.MANAGE)
    boss = holder(PositionFactory(unit=unit), *P.ALL)

    def invoice(ref, name, amount, date, due):
        return acc.post_entry(actor=None, entity_id=entity.id, journal_code="VT", date=date, label=f"Facture {name}",
                              lines=[L(account="411", debit=Decimal(amount), partner_ref=ref, partner_name=name,
                                       due_date=due),
                                     L(account="701", credit=Decimal(amount))])

    def paid(ref, name, amount, date):
        return acc.post_entry(actor=None, entity_id=entity.id, journal_code="BQ", date=date, label=f"Règlement {name}",
                              lines=[L(account="521", debit=Decimal(amount)),
                                     L(account="411", credit=Decimal(amount), partner_ref=ref, partner_name=name)])

    return type("C", (), {"entity": entity, "collector": collector, "boss": boss, "invoice": staticmethod(invoice),
                          "paid": staticmethod(paid),
                          "outsider": holder(PositionFactory(unit=UnitFactory(entity=EntityFactory())), *P.ALL)})
