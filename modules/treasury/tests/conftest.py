"""Shared fixture of the treasury tests."""

from __future__ import annotations

import datetime as dt

import pytest

from modules.treasury import permissions as P
from modules.treasury import services as svc
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

D = dt.date(2026, 5, 4)

OFX = """OFXHEADER:100
<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS><BANKTRANLIST>
<STMTTRN><TRNTYPE>CREDIT<DTPOSTED>20260505<TRNAMT>150000<FITID>A1<NAME>VIR CLIENT MBARGA</STMTTRN>
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20260506<TRNAMT>-2500<FITID>A2<NAME>FRAIS TENUE DE COMPTE</STMTTRN>
</BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>"""


@pytest.fixture
def t(db):
    entity = EntityFactory(country="CM", currency="XAF")
    unit = UnitFactory(entity=entity)
    boss = holder(PositionFactory(unit=unit), *P.ALL)
    cashier = holder(PositionFactory(unit=unit), P.VIEW, P.RECORD, P.COUNT)
    bank = svc.create_account(actor=boss, entity_id=entity.id, code="sgc", name="SGC", kind="bank", currency="XAF",
                              opening_balance="1000000", opening_date=dt.date(2026, 1, 1),
                              account_number="CM21123456789",
                              overdraft_limit="50000")
    cash = svc.create_account(actor=boss, entity_id=entity.id, code="caisse", name="Caisse", kind="cash",
                              currency="XAF", opening_date=dt.date(2026, 1, 1))
    return type("T", (), {"entity": entity, "boss": boss, "cashier": cashier, "bank": bank, "cash": cash,
                          "approver": holder(PositionFactory(unit=unit), P.VIEW, P.APPROVE),
                          "outsider": holder(PositionFactory(unit=UnitFactory(entity=EntityFactory())), *P.ALL)})
