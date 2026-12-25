"""RG01–RG06 of the financial compliance pack, configuration check, defaults, API rights."""
import datetime as dt
from decimal import Decimal

import pytest
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from country_packs.compliance_finance import services as s
from country_packs.compliance_finance.models import LoanClass
from country_packs.compliance_finance.settings import scale_complete
from omni.core.settings import set_setting
from omni.sector import RuleError
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder


@pytest.fixture
def ent(db):
    return EntityFactory(name="EMF Espoir")


def test_defaults_installed_once_and_scale_complete(ent):
    assert LoanClass.objects.filter(entity=ent).count() == 6
    assert s.install_defaults(ent) == 0 and scale_complete(ent.pk)
    LoanClass.objects.filter(entity=ent, code="loss").update(max_days=720)
    assert not scale_complete(ent.pk)                                   # C01


@pytest.mark.parametrize("days,code,provision", [(0, "performing", "0.00"), (15, "watch", "0.00"),
                                                  (45, "doubtful_1", "250.00"), (400, "loss", "1000.00")])
def test_rg01_rg02_classification_and_provision(ent, days, code, provision):
    r = s.classify_loan(entity_id=ent.pk, days_past_due=days, outstanding=Decimal("1000"))
    assert r["class"] == code and r["provision"] == Decimal(provision)


def test_rg03_effective_rate_of_a_simple_loan():
    # 100 000 received, 110 000 repaid one year later → 10 %
    rate = s.effective_annual_rate(disbursed_on=dt.date(2026, 1, 1), net_amount=Decimal("100000"),
                                   repayments=[(dt.date(2027, 1, 1), Decimal("110000"))])
    assert rate == Decimal("10.00")


def test_rg03_fees_raise_the_effective_rate():
    rate = s.effective_annual_rate(disbursed_on=dt.date(2026, 1, 1), net_amount=Decimal("98000"),
                                   repayments=[(dt.date(2027, 1, 1), Decimal("110000"))])
    assert rate > Decimal("12")


def test_rg04_usury_blocks_or_warns(ent):
    assert s.check_usury(entity_id=ent.pk, rate=Decimal("20"))["ok"]
    with pytest.raises(RuleError):
        s.check_usury(entity_id=ent.pk, rate=Decimal("30"))
    from django.contrib.auth import get_user_model
    root = get_user_model().objects.create_superuser("root", "r@x.io", "x")
    set_setting("compliance_finance", "usury.block", False, actor=root, level="organisation", target_id=ent.organisation_id)
    assert s.check_usury(entity_id=ent.pk, rate=Decimal("30"))["ok"] is False


def test_rg05_rg06_ratios_and_portfolio_at_risk(ent):
    r = {x["ratio"]: x for x in s.prudential_ratios(
        entity_id=ent.pk, equity=Decimal("100"), risk_weighted_assets=Decimal("800"), liquid_assets=Decimal("90"),
        short_term_liabilities=Decimal("100"), largest_exposure=Decimal("20"))}
    assert r["solvency"]["complies"] and not r["liquidity"]["complies"] and not r["single_exposure"]["complies"]
    par = s.portfolio_at_risk(entity_id=ent.pk, loans=[(0, Decimal("700")), (45, Decimal("300"))])
    assert par["rate"] == Decimal("30.00")


def test_api_rights(ent):
    viewer = holder(PositionFactory(unit=UnitFactory(entity=ent)), "compliance_finance.view_loanclass")
    api = APIClient()
    api.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.create(user=viewer).key}")
    assert api.get("/api/v1/compliance_finance/loan-classes").json()["total"] == 6
    pk = LoanClass.objects.filter(entity=ent).first().pk
    assert api.patch(f"/api/v1/compliance_finance/loan-classes/{pk}", {"provision_rate": "5"},
                     format="json").status_code == 403


def test_screens_schema(db):
    from omni.vertical_testing import world
    w = world("compliance_finance", extra=("compliance_finance.view_loanclass", "compliance_finance.change_loanclass"))
    d = w.api.get("/api/v1/compliance_finance/_schema").json()
    assert d["rights"]["manage"] and [r["slug"] for r in d["resources"]] == ["loan-classes", "usury-rates", "prudential-norms", "prudential-reports", "prudential-lines"]


# ── v0.2 ────────────────────────────────────────────────────────────────────────────────────────
def test_rg04_usury_by_category_and_date(ent):
    from country_packs.compliance_finance.models import UsuryRate
    assert s.usury_rate(entity_id=ent.pk) == Decimal("24")                 # P01 when no table
    UsuryRate.objects.create(entity=ent, category="all", valid_from=dt.date(2026, 1, 1), rate=Decimal("22"))
    UsuryRate.objects.create(entity=ent, category="microcredit", valid_from=dt.date(2026, 7, 1), rate=Decimal("27"))
    assert s.usury_rate(entity_id=ent.pk, category="microcredit", on=dt.date(2026, 6, 30)) == Decimal("22")
    assert s.usury_rate(entity_id=ent.pk, category="microcredit", on=dt.date(2026, 7, 1)) == Decimal("27")
    assert s.check_usury(entity_id=ent.pk, rate=Decimal("25"), category="microcredit",
                         on=dt.date(2026, 8, 1))["ok"]
    with pytest.raises(RuleError, match="RG04"):
        s.check_usury(entity_id=ent.pk, rate=Decimal("25"), on=dt.date(2026, 8, 1))


def test_rg08_restructured_rg09_guarantees(ent):
    r = s.classify_loan(entity_id=ent.pk, days_past_due=0, outstanding=Decimal("1000"), restructured=True)
    assert r["class"] == "watch"
    r = s.classify_loan(entity_id=ent.pk, days_past_due=45, outstanding=Decimal("1000"),
                        guarantees=Decimal("600"))
    assert r["provision"] == Decimal("100.00")                             # 25 % of (1000 − 600)


def test_rg05_rg07_prudential_statement(ent):
    from country_packs.compliance_finance.models import PrudentialNorm, PrudentialReport
    from omni.testing import UserFactory
    assert PrudentialNorm.objects.filter(entity=ent).count() == 6
    preparer, controller = UserFactory(is_superuser=True), UserFactory(is_superuser=True)
    rep = PrudentialReport.objects.create(entity=ent, period_end=dt.date(2026, 12, 31), created_by=preparer)
    with pytest.raises(RuleError, match="RG07"):
        s.validate_report(rep, actor=controller)                           # not computed
    values = {"solvency": (120, 1000), "liquidity": (150, 100), "transformation": (60, 100),
              "single_exposure": (20, 120), "insiders": (10, 120), "fixed_assets": (120, 100)}
    rep = s.compute_report(rep, actor=preparer, values=values)
    assert rep.complies is False                                           # single exposure 16.67 % > 15 %
    assert rep.lines.get(norm__code="solvency").value == Decimal("12.00")
    with pytest.raises(RuleError, match="RG07"):
        s.validate_report(rep, actor=preparer)
    rep = s.validate_report(rep, actor=controller)
    with pytest.raises(RuleError, match="RG07"):
        s.file_report(rep, actor=controller)
    assert s.file_report(rep, actor=controller, reference="COBAC-2026-12").state == "filed"
