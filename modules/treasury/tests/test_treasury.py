"""Module 27 — accounts, movements (RG01, RG02, RG07), transfers (RG03), statements (RG04), reconciliation
(RG05), cash count (RG06), position, rights, sensitive field, API."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from modules.treasury import services as svc
from modules.treasury.models import CashMovement, MatchingRule, MovementCategory, StatementLine
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import UserFactory
from omni.testing_core import api_as

D = dt.date(2026, 5, 4)

OFX = """OFXHEADER:100
<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS><BANKTRANLIST>
<STMTTRN><TRNTYPE>CREDIT<DTPOSTED>20260505<TRNAMT>150000<FITID>A1<NAME>VIR CLIENT MBARGA</STMTTRN>
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20260506<TRNAMT>-2500<FITID>A2<NAME>FRAIS TENUE DE COMPTE</STMTTRN>
</BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>"""




def test_defaults_categories_from_pack(t):
    assert MovementCategory.objects.get(entity=t.entity, code="bank_fees").account_code == "631"


def test_rg02_funds_and_overdraft(t):
    with pytest.raises(ValidationError):
        svc.record_movement(actor=t.cashier, account=t.cash, date=D, amount="-1", label="Achat")
    svc.record_movement(actor=t.cashier, account=t.bank, date=D, amount="-1050000", label="Gros paiement")
    assert svc.balance(t.bank) == Decimal(-50000)
    with pytest.raises(ValidationError):
        svc.record_movement(actor=t.cashier, account=t.bank, date=D, amount="-1", label="X")
    set_setting("treasury", "cash.allow_negative", True, actor=UserFactory(is_superuser=True), target_id=t.entity.id)
    assert svc.record_movement(actor=t.cashier, account=t.cash, date=D, amount="-10", label="X").amount == -10


def test_rg01_cancel_and_public_interface_idempotent(t):
    kw = {"actor": None, "account": t.cash, "date": D, "amount": "5000", "label": "Vente comptoir",
          "category_code": "sales", "source": "pos", "source_ref": "T-1"}
    m = svc.record_movement(**kw)
    assert svc.record_movement(**kw).pk == m.pk
    with pytest.raises(ValidationError):
        svc.cancel_movement(actor=t.cashier, movement=m, reason=" ")
    svc.cancel_movement(actor=t.cashier, movement=m, reason="Erreur de saisie")
    assert svc.balance(t.cash) == 0
    with pytest.raises(InvalidTransition):
        svc.cancel_movement(actor=t.cashier, movement=m, reason="encore")
    with pytest.raises(ValidationError):
        svc.record_movement(actor=t.cashier, account=t.cash, date=D, amount="1", label="X", category_code="nope")


def test_rg03_transfer_and_approval(t):
    tr = svc.request_transfer(actor=t.cashier, source=t.bank, target=t.cash, date=D, amount="200000")
    assert tr.state == "done" and svc.balance(t.cash) == 200000 and tr.movements.count() == 2
    set_setting("treasury", "transfer.approval_threshold", "100000", actor=UserFactory(is_superuser=True),
                target_id=t.entity.id)
    big = svc.request_transfer(actor=t.cashier, source=t.bank, target=t.cash, date=D, amount="150000")
    assert big.state == "pending" and svc.balance(t.cash) == 200000
    with pytest.raises(PermissionDenied):
        svc.decide_transfer(actor=t.cashier, transfer=big, approve=True)
    svc.decide_transfer(actor=t.approver, transfer=big, approve=True)
    assert svc.balance(t.cash) == 350000
    with pytest.raises(InvalidTransition):
        svc.decide_transfer(actor=t.approver, transfer=big, approve=False, reason="trop tard")
    eur = svc.create_account(actor=t.boss, entity_id=t.entity.id, code="eur", name="Compte EUR", kind="bank",
                             currency="EUR", opening_date=dt.date(2026, 1, 1))
    with pytest.raises(ValidationError):
        svc.request_transfer(actor=t.cashier, source=t.bank, target=eur, date=D, amount="6560")
    fx = svc.request_transfer(actor=t.cashier, source=t.bank, target=eur, date=D, amount="65596", rate="0.0015245")
    assert fx.target_amount == Decimal("100.00")


def test_rg04_rg05_ofx_import_dedupe_and_reconcile(t):
    pending = svc.record_movement(actor=t.cashier, account=t.bank, date=D, amount="150000", label="Facture F12")
    MatchingRule.objects.create(entity=t.entity, contains="frais", category=MovementCategory.objects.get(
        entity=t.entity, code="bank_fees"))
    dry = svc.import_statement(actor=t.boss, account=t.bank, content=OFX, fmt="ofx", dry_run=True)
    assert dry["new"] == 2 and not StatementLine.objects.exists()
    rep = svc.import_statement(actor=t.boss, account=t.bank, content=OFX, fmt="ofx", file_name="mai.ofx")
    assert (rep["new"], rep["matched"], rep["created"]) == (2, 1, 1)
    pending.refresh_from_db()
    assert pending.reconciled_at is not None
    with pytest.raises(ValidationError):
        svc.cancel_movement(actor=t.cashier, movement=pending, reason="x")                 # reconciled
    again = svc.import_statement(actor=t.boss, account=t.bank, content=OFX, fmt="ofx")
    assert again["new"] == 0 and again["duplicates"] == 2
    line = StatementLine.objects.get(external_id="A1")
    svc.unreconcile_line(actor=t.boss, line=line)
    svc.reconcile_line(actor=t.boss, line=line, movement=pending)
    with pytest.raises(ValidationError):
        svc.import_statement(actor=t.boss, account=t.bank, content="nothing here", fmt="ofx")


def test_csv_formats(t):
    content = "Date;Libellé;Débit;Crédit\n05/05/2026;Frais;2 500,00;\n06/05/2026;Dépôt;;10 000\n"
    rows = svc.parse_csv(content)
    assert [r["amount"] for r in rows] == [Decimal("-2500.00"), Decimal("10000")]
    assert svc.parse_csv("2026-05-05,Loyer,-150000,REF1\n")[0]["reference"] == "REF1"
    with pytest.raises(ValidationError):
        svc.parse_csv("date;label;amount\nhier;x;abc\n")
    rep = svc.import_statement(actor=t.boss, account=t.bank, content=content + "05/05/2026;Frais;2 500,00;\n",
                               fmt="csv")
    assert rep["new"] == 3                                     # identical line twice in a file is kept twice


def test_rg06_cash_count(t):
    svc.record_movement(actor=t.cashier, account=t.cash, date=D, amount="17500", label="Recettes")
    assert "10000" in svc.denominations(t.cash)
    with pytest.raises(ValidationError):
        svc.count_cash(actor=t.cashier, account=t.cash, lines=[("10000", 1), ("5000", 1)], date=D)   # no reason
    cc = svc.count_cash(actor=t.cashier, account=t.cash, lines=[("10000", 1), ("5000", 1)], date=D,
                        reason="Rendu de monnaie")
    assert cc.difference == Decimal(-2500) and svc.balance(t.cash) == 15000
    assert svc.count_cash(actor=t.cashier, account=t.cash, counted="15000", date=D).difference == 0
    with pytest.raises(ValidationError):
        svc.count_cash(actor=t.cashier, account=t.bank, counted="1")


def test_rg07_close_account(t):
    with pytest.raises(ValidationError):
        svc.close_account(actor=t.boss, account=t.bank)
    svc.close_account(actor=t.boss, account=t.cash)
    with pytest.raises(ValidationError):
        svc.record_movement(actor=t.cashier, account=t.cash, date=D, amount="1", label="X")


def test_position_and_forecast(t):
    svc.add_forecast(actor=None, entity_id=t.entity.id, date=D + dt.timedelta(days=10), amount="-300000",
                     label="Loyer", source="contracts", source_ref="c1")
    svc.add_forecast(actor=None, entity_id=t.entity.id, date=D + dt.timedelta(days=10), amount="-310000",
                     label="Loyer", source="contracts", source_ref="c1")
    pos = svc.position(t.entity.id, D)
    assert pos["totals"]["XAF"] == "1000000"
    assert pos["forecast"][0] == {"days": 30, "flow": "-310000"}


def test_rights_and_isolation(t):
    with pytest.raises(PermissionDenied):
        svc.create_account(actor=t.cashier, entity_id=t.entity.id, code="x", name="X", kind="cash", currency="XAF")
    with pytest.raises(PermissionDenied):
        svc.record_movement(actor=t.outsider, account=t.cash, date=D, amount="1", label="X")
    with pytest.raises(PermissionDenied):
        svc.import_statement(actor=t.cashier, account=t.bank, content=OFX, fmt="ofx")


def test_api_and_sensitive_number(t):
    c = api_as(t.cashier)
    accounts = c.get(f"/api/v1/treasury/accounts?entity={t.entity.id}").json()["data"]
    assert next(a for a in accounts if a["code"] == "sgc")["account_number"] == "•••• 6789"
    assert next(a for a in api_as(t.boss).get(f"/api/v1/treasury/accounts?entity={t.entity.id}").json()["data"]
                if a["code"] == "sgc")["account_number"] == "CM21123456789"
    r = c.post(f"/api/v1/treasury/movements?entity={t.entity.id}", {"account_id": str(t.cash.pk), "date": "2026-05-04",
                                                                    "amount": "2000", "label": "Vente"}, format="json")
    assert r.status_code == 201
    assert c.post(f"/api/v1/treasury/movements/{r.json()['id']}/cancel", {"reason": "doublon"},
                  format="json").json()["state"] == "cancelled"
    assert c.get(f"/api/v1/treasury/position?entity={t.entity.id}").status_code == 200
    boss = api_as(t.boss)
    rep = boss.post(f"/api/v1/treasury/accounts/{t.bank.pk}/statements", {"content": OFX, "format": "ofx"},
                    format="json")
    assert rep.status_code == 201 and rep.json()["new"] == 2
    detail = boss.get(f"/api/v1/treasury/accounts/{t.bank.pk}").json()
    assert len(detail["unreconciled"]) == 2
    lid = detail["unreconciled"][0]["id"]
    assert boss.post(f"/api/v1/treasury/lines/{lid}/reconcile", {"category": "sales"},
                     format="json").status_code == 200
    cnt = c.post(f"/api/v1/treasury/accounts/{t.cash.pk}/count", {"counted": "0"}, format="json")
    assert cnt.status_code == 201 and cnt.json()["difference"] == "0.0000"
    assert api_as(t.outsider).get(f"/api/v1/treasury/accounts?entity={t.entity.id}").status_code == 403
    assert CashMovement.objects.filter(entity=t.entity).exists()
