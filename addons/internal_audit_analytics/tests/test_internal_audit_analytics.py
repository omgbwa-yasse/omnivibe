"""Add-on internal_audit_analytics: tests on posted entries, Benford, review of anomalies."""

import datetime as dt
from decimal import Decimal

import pytest

from addons.internal_audit_analytics import defaults
from addons.internal_audit_analytics import services as s
from addons.internal_audit_analytics.models import AnalyticRun, Anomaly
from addons.internal_audit_analytics.workflows import anomaly_flow
from modules.accounting import services as acc
from modules.accounting.models import FiscalYear, Ledger
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world

L = acc.LineIn
SAT = dt.date(2026, 3, 14)  # a Saturday


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("internal_audit_analytics")
    w.a.country, w.a.currency = "CM", "XAF"
    w.a.save()
    acc.install_defaults(entity_id=w.a.id)
    ledger = Ledger.objects.get(entity=w.a)
    if not FiscalYear.objects.filter(ledger=ledger, start=dt.date(2026, 1, 1)).exists():
        acc.open_fiscal_year(actor=None, ledger=ledger, start=dt.date(2026, 1, 1))
    defaults.install(w.a)

    def post(day, lines, label="Écriture"):
        acc.post_entry(actor=None, entity_id=w.a.id, journal_code="OD", date=day, label=label, lines=lines)

    for day in (dt.date(2026, 3, 2), dt.date(2026, 3, 9)):  # same supplier invoice twice
        post(day, [L("605", debit=Decimal(250000)), L("401", credit=Decimal(250000), partner_name="Papeterie")])
    for day in (dt.date(2026, 3, 16), dt.date(2026, 3, 17), dt.date(2026, 3, 18)):  # split under 500 000
        post(
            day,
            [
                L("401", debit=Decimal(200000), partner_name="Garage"),
                L("521", credit=Decimal(200000), partner_name="Garage"),
            ],
        )
    post(SAT, [L("622", debit=Decimal(30000)), L("521", credit=Decimal(30000))])
    w.run = AnalyticRun.objects.create(entity=w.a, start=dt.date(2026, 3, 1), end=dt.date(2026, 3, 31))
    return w


def test_contract_defaults(w):
    assert_contract("internal_audit_analytics")
    assert_defaults_idempotent("internal_audit_analytics", w.a)


def test_rg01_rg02_tests_flag_the_right_entries(w):
    out = s.execute(w.run, w.manager)
    assert out["entries"] == 6
    by = out["by_test"]
    assert by["week-end"] == 2 and by["benford"] == 0
    flagged = {(a.test.code, a.partner) for a in Anomaly.objects.filter(run=w.run)}
    assert {("doublons", "Papeterie"), ("fractionnement", "Garage")} <= flagged
    assert by["fractionnement"] == 5  # Garage 3 × 200 000, and the 2 Papeterie invoices (500 000 in 7 days)
    assert s.execute(AnalyticRun.objects.get(pk=w.run.pk), w.manager)["anomalies"] == out["anomalies"]  # replaced


def test_rg03_benford():
    conform = [Decimal(10 ** (k / 1000)) * 100 for k in range(3000)]  # log-uniform: follows Benford
    assert s.benford(conform)["mad"] < 5
    assert s.benford([Decimal("900")] * 200)["mad"] > 100


def test_rg04_review(w):
    s.execute(w.run, w.manager)
    a = Anomaly.objects.filter(run=w.run, test__code="week-end").first()
    with pytest.raises(Exception, match="RG04"):
        anomaly_flow.run(a, "justify", actor=w.manager)
    assert (
        anomaly_flow.run(a, "justify", actor=w.manager, data={"justification": "Permanence du samedi"}).status
        == "justified"
    )
    b = Anomaly.objects.filter(run=w.run, status="open").first()
    with pytest.raises(Exception, match="RG04"):
        anomaly_flow.run(b, "escalate", actor=w.manager, data={})
    assert w.api_b.get("/api/v1/internal_audit_analytics/anomalies").json()["total"] == 0
