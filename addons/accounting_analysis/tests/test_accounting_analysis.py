"""Add-on accounting_analysis: SIG, ratios, N / N-1, ledger analysis, CSV import with simulation."""

import datetime as dt
from decimal import Decimal

import pytest

from addons.accounting_analysis import services as s
from addons.accounting_analysis.models import BalanceImport
from modules.accounting import services as svc
from modules.accounting.tests.conftest import books  # noqa: F401 — fixture reused
from omni.core.permissions import PermissionDenied

pytestmark = pytest.mark.django_db
L = svc.LineIn

BAL = {
    "101": Decimal("-1000000"),
    "162": Decimal("-500000"),
    "24": Decimal("800000"),
    "31": Decimal("200000"),
    "411": Decimal("300000"),
    "401": Decimal("-250000"),
    "521": Decimal("650000"),
    "701": Decimal("-2000000"),
    "601": Decimal("1200000"),
    "622": Decimal("150000"),
    "661": Decimal("300000"),
    "681": Decimal("100000"),
    "671": Decimal("50000"),
    "891": Decimal("50000"),
}


def test_rg02_sig():
    g = {k: v["amount"] for k, v in s.sig(BAL).items()}
    assert g["CA"] == 2000000 and g["MC"] == 800000 and g["VA"] == 650000
    assert g["EBE"] == 350000 and g["RE"] == 250000 and g["RF"] == -50000 and g["RN"] == 150000


def test_rg03_ratios():
    r = {k: v["value"] for k, v in s.ratios(BAL).items()}
    assert r["marge_nette"] == Decimal("7.5")
    assert r["delai_clients"] == 54
    assert r["liquidite_generale"] == Decimal("4.60")  # (200 + 300 + 650) / 250
    assert r["endettement"] == Decimal("0.43")  # 500 / (1 000 + 150)


def test_rg04_comparison():
    prev = dict(BAL, **{"701": Decimal("-1600000")})
    out = s.analyse(BAL, prev)
    assert out["sig"]["CA"]["previous"] == "1600000.00" and out["sig"]["CA"]["change"] == "25.0"


def test_rg01_ledger_analysis(books):  # noqa: F811
    kw = {"actor": books.chief, "entity_id": books.entity.id, "date": dt.date(2026, 3, 10)}
    svc.post_entry(
        journal_code="OD",
        label="Vente",
        lines=[L("411", debit=Decimal(300000), partner_name="C"), L("701", credit=Decimal(300000))],
        **kw,
    )
    out = s.analyse_ledger(
        actor=books.chief, entity_id=books.entity.id, start=dt.date(2026, 1, 1), end=dt.date(2026, 12, 31)
    )
    assert out["sig"]["CA"]["amount"] == "300000.00" and out["sig"]["CA"]["previous"] == "0.00"
    with pytest.raises(PermissionDenied):
        s.analyse_ledger(
            actor=books.outsider, entity_id=books.entity.id, start=dt.date(2026, 1, 1), end=dt.date(2026, 12, 31)
        )


def test_rg05_csv_import_simulation_and_errors():
    rows, errors = s.parse_csv("compte;libellé;débit;crédit\n701;Ventes;;1 000,00\n521;Banque;1000;\nabc;x;1;1\n")
    assert len(rows) == 2 and errors == ["Ligne 4 : compte « abc » non numérique."]
    _, errors = s.parse_csv("701;Ventes;0;1000\n521;Banque;900;0\n")
    assert errors and "déséquilibrée" in errors[0]


def test_import_and_analysis(books):  # noqa: F811
    from omni.vertical_testing import world

    w = world("accounting_analysis")
    bi = BalanceImport.objects.create(entity=w.a, name="Client SARL", period_end=dt.date(2025, 12, 31))
    csv = "701;Ventes;0;1000;0;800\n521;Banque;1000;0;800;0\n"
    assert s.import_lines(bi, w.manager, {"csv": csv, "simulate": True}) == {"simulated": True, "rows": 2, "errors": []}
    assert bi.lines.count() == 0
    s.import_lines(bi, w.manager, {"csv": csv})
    out = s.import_analysis(bi)
    assert out["sig"]["CA"]["amount"] == "1000.00" and out["sig"]["CA"]["change"] == "25.0"
    assert w.api_b.get("/api/v1/accounting_analysis/imports").json()["total"] == 0


def test_contract():
    from omni.vertical_testing import assert_contract

    assert_contract("accounting_analysis")
