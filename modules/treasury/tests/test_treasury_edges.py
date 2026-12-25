"""Module 27 — edge cases: account validation (F01), movement guards (RG01, RG07), transfers (RG03),
statement parsing (RG04), reconciliation guards (RG05), cash count (RG06), forecast."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from modules.treasury import services as svc
from modules.treasury.models import ForecastItem, StatementLine
from modules.treasury.tests.test_treasury import D
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing_core import api_as


def _account(t, **kw):
    return svc.create_account(**{"actor": t.boss, "entity_id": t.entity.id, "code": "mm", "name": "MoMo",
                                 "kind": "mobile_money", "currency": "XAF", **kw})


def test_f01_account_validation(t):
    for kw in ({"code": " "}, {"code": "sgc"}, {"kind": "safe"}, {"currency": "FCFA"}):
        with pytest.raises(ValidationError):
            _account(t, **kw)
    acc = svc.update_account(actor=t.boss, account=t.bank, name=" SGC Douala ", overdraft_limit="")
    assert acc.name == "SGC Douala" and acc.overdraft_limit == 0


def test_rg01_rg07_movement_guards(t):
    rec = lambda **kw: svc.record_movement(**{"actor": t.cashier, "account": t.bank, "date": D,  # noqa: E731
                                              "amount": "1000", "label": "Vente", **kw})
    for kw in ({"date": dt.date(2025, 12, 31)}, {"amount": "0"}, {"label": " "}, {"category_code": "nope"}):
        with pytest.raises(ValidationError):
            rec(**kw)
    first = rec(source="sales.payment", source_ref="P1")
    assert rec(source="sales.payment", source_ref="P1").pk == first.pk
    closed = _account(t, code="old")
    svc.close_account(actor=t.boss, account=closed)
    with pytest.raises(ValidationError):
        svc.record_movement(actor=t.boss, account=closed, date=D, amount="5", label="x")


def test_cancel_guards(t):
    m = svc.record_movement(actor=t.cashier, account=t.bank, date=D, amount="1000", label="Vente")
    with pytest.raises(ValidationError):
        svc.cancel_movement(actor=t.boss, movement=m, reason=" ")
    svc.cancel_movement(actor=t.boss, movement=m, reason="Erreur")
    with pytest.raises(InvalidTransition):
        svc.cancel_movement(actor=t.boss, movement=m, reason="Encore")
    tr = svc.request_transfer(actor=t.boss, source=t.bank, target=t.cash, date=D, amount="10")
    with pytest.raises(ValidationError):
        svc.cancel_movement(actor=t.boss, movement=tr.movements.first(), reason="x")


def test_rg03_transfer_guards(t):
    for kw in ({"target": t.bank}, {"amount": "0"}):
        with pytest.raises(ValidationError):
            svc.request_transfer(**{"actor": t.boss, "source": t.bank, "target": t.cash, "date": D,
                                    "amount": "10", **kw})
    eur = _account(t, code="eur", kind="bank", currency="EUR")
    with pytest.raises(ValidationError):                       # two currencies: a rate is required
        svc.request_transfer(actor=t.boss, source=t.bank, target=eur, date=D, amount="65596")


def test_rg03_reject_needs_reason_and_is_final(t):
    set_setting("treasury", "transfer.approval_threshold", "1000", actor=t.boss, level="entity",
                target_id=t.entity.id)
    tr = svc.request_transfer(actor=t.boss, source=t.bank, target=t.cash, date=D, amount="900000")
    assert tr.state == "pending"
    with pytest.raises(PermissionDenied):                       # SoD1
        svc.decide_transfer(actor=t.boss, transfer=tr, approve=True)
    with pytest.raises(ValidationError):
        svc.decide_transfer(actor=t.approver, transfer=tr, approve=False, reason=" ")
    svc.decide_transfer(actor=t.approver, transfer=tr, approve=False, reason="Pas maintenant")
    with pytest.raises(InvalidTransition):
        svc.decide_transfer(actor=t.approver, transfer=tr, approve=True)


def test_rg04_parsers(t):
    rows = svc.parse_csv("date,label,debit,credit\n05/05/2026,Frais,2500,\n06.05.2026,Client,,1000\n")
    assert [r["amount"] for r in rows] == [Decimal("-2500"), Decimal("1000")]
    assert svc.parse_csv("  \n") == []
    with pytest.raises(ValidationError):
        svc.parse_csv("date;label;amount\nhier;x;1\n")
    with pytest.raises(ValidationError):
        svc.parse_ofx("hello")
    with pytest.raises(ValidationError):
        svc.parse_ofx("<OFX><STMTTRN><DTPOSTED>2026XX01<TRNAMT>abc<FITID>Z</STMTTRN></OFX>")
    with pytest.raises(ValidationError):
        svc.import_statement(actor=t.boss, account=t.bank, content="", fmt="xls")


def test_rg05_reconcile_guards(t):
    report = svc.import_statement(actor=t.boss, account=t.bank, fmt="csv",
                                  content="date;label;amount\n2026-05-05;Client;1000\n2026-05-06;Frais;-50\n")
    assert report["new"] == 2
    line, fees = StatementLine.objects.filter(account=t.bank).order_by("date")
    other = svc.record_movement(actor=t.boss, account=t.bank, date=D, amount="999", label="Autre")
    with pytest.raises(ValidationError):
        svc.reconcile_line(actor=t.boss, line=line, movement=other)
    svc.reconcile_line(actor=t.boss, line=fees, category_code="bank_fees")
    fees.refresh_from_db()
    with pytest.raises(ValidationError):
        svc.reconcile_line(actor=t.boss, line=fees)
    with pytest.raises(ValidationError):                       # reconciled: unmatch first (RG05)
        svc.cancel_movement(actor=t.boss, movement=fees.movement, reason="x")


def test_rg06_cash_count_inputs(t):
    with pytest.raises(ValidationError):
        svc.count_cash(actor=t.boss, account=t.bank, date=D, counted="0")
    with pytest.raises(ValidationError):
        svc.count_cash(actor=t.boss, account=t.cash, date=D)
    with pytest.raises(ValidationError):
        svc.count_cash(actor=t.boss, account=t.cash, date=D, lines=[("500", -1)])
    assert svc.count_cash(actor=t.boss, account=t.cash, date=D, counted="0") is not None
    assert svc.denominations(t.cash)


def test_forecast_and_position(t):
    item = svc.add_forecast(actor=None, entity_id=t.entity.id, date=D + dt.timedelta(days=10), amount="5000",
                            label="Facture", source="sales.invoice", source_ref="F1")
    again = svc.add_forecast(actor=None, entity_id=t.entity.id, date=D + dt.timedelta(days=10), amount="6000",
                             label="Facture", source="sales.invoice", source_ref="F1")
    assert again.pk == item.pk and ForecastItem.objects.get(pk=item.pk).amount == Decimal(6000)
    svc.add_forecast(actor=t.cashier, entity_id=t.entity.id, date=D + dt.timedelta(days=45), amount="-1000",
                     label="Loyer")
    pos = svc.position(t.entity.id, on=D, horizon_days=45)
    assert [f["days"] for f in pos["forecast"]] == [30]
    assert pos["totals"]["XAF"] == "1000000"


def test_api_creates_an_account(t):
    """Regression: the API passed `name` twice to the service (500), found by the browser journey."""
    resp = api_as(t.boss).post("/api/v1/treasury/accounts", {
        "entity_id": t.entity.id, "code": "momo", "name": "MoMo", "kind": "mobile_money", "currency": "XAF",
        "opening_balance": "0", "opening_date": "2026-01-01", "institution": "MTN", "overdraft_limit": ""},
        format="json")
    assert resp.status_code == 201, resp.content
    assert resp.json()["name"] == "MoMo"
