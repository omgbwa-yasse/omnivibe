"""Add-on accounting_dsf_cm: RG01–RG04."""

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from addons.accounting_dsf_cm import services as s
from modules.accounting import services as svc
from modules.accounting.models import FiscalYear
from modules.accounting.tests.conftest import books  # noqa: F401 — fixture reused
from omni.core.permissions import PermissionDenied
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db
L = svc.LineIn


@pytest.fixture
def y(books):  # noqa: F811
    kw = {"actor": books.chief, "entity_id": books.entity.id, "date": dt.date(2026, 3, 10)}
    svc.post_entry(
        journal_code="OD",
        label="Apport",
        lines=[L("521", debit=Decimal(1000000)), L("101", credit=Decimal(1000000))],
        **kw,
    )
    svc.post_entry(
        journal_code="OD",
        label="Vente",
        lines=[L("411", debit=Decimal(300000), partner_name="Client"), L("701", credit=Decimal(300000))],
        **kw,
    )
    svc.post_entry(
        journal_code="OD",
        label="Loyer",
        lines=[L("622", debit=Decimal(100000)), L("401", credit=Decimal(100000), partner_name="Bailleur")],
        **kw,
    )
    books.fy = FiscalYear.objects.get(ledger=books.ledger, start=dt.date(2026, 1, 1))
    return books


def test_rg01_rg02_statements_and_checks(y):
    v = s.compute(y.fy)
    assert v["ok"], v["checks"]
    lines = {ln["code"]: Decimal(ln["amount"]) for ln in v["balance_sheet"]}
    assert lines["BT"] == 1000000 and lines["BI"] == 300000 and lines["CJ"] == 200000
    assert Decimal(v["totals"]["result"]) == 200000
    assert all(ln["previous"] == "0" for ln in v["income_statement"])


def test_rg03_freeze_rules(y):
    with pytest.raises(PermissionDenied):
        s.set_identity(actor=y.clerk, fy=y.fy, data={"niu": "M012345678901A"})
    with pytest.raises(ValidationError):  # P02: year still open
        s.freeze(actor=y.chief, fy=y.fy)
    y.fy.state = FiscalYear.State.CLOSED
    y.fy.save(update_fields=["state"])
    with pytest.raises(ValidationError):  # NIU missing
        s.freeze(actor=y.chief, fy=y.fy)
    s.set_identity(actor=y.chief, fy=y.fy, data={"niu": "M012345678901A", "activity": "Négoce"})
    p = s.freeze(actor=y.chief, fy=y.fy)
    assert p.state == "frozen" and Decimal(p.snapshot["totals"]["result"]) == 200000
    with pytest.raises(ValidationError):
        s.set_identity(actor=y.chief, fy=y.fy, data={"niu": "X"})


def test_rg04_file_after_freeze_and_export(y):
    with pytest.raises(ValidationError):
        s.file(actor=y.chief, fy=y.fy, reference="DSF-1")
    y.fy.state = FiscalYear.State.CLOSED
    y.fy.save(update_fields=["state"])
    s.set_identity(actor=y.chief, fy=y.fy, data={"niu": "M012345678901A"})
    s.freeze(actor=y.chief, fy=y.fy)
    p = s.file(actor=y.chief, fy=y.fy, reference="DSF-2027-0042", filed_on="2027-03-15")
    assert p.state == "filed"
    csv_text = s.export_csv(y.fy)
    assert "BILAN" in csv_text and "M012345678901A" in csv_text


def test_api(y):
    api = client(y.chief)
    r = api.get(f"/api/v1/accounting_dsf_cm/years?entity={y.entity.id}")
    assert r.status_code == 200 and r.json()["items"][0]["state"] == "draft"
    r = api.get(f"/api/v1/accounting_dsf_cm/years/{y.fy.pk}")
    assert r.status_code == 200 and r.json()["ok"] and r.json()["can_act"]
    r = api.post(f"/api/v1/accounting_dsf_cm/years/{y.fy.pk}/freeze", {}, format="json")
    assert r.status_code == 422
    assert client(y.outsider).get(f"/api/v1/accounting_dsf_cm/years/{y.fy.pk}").status_code == 404
    assert api.get(f"/api/v1/accounting_dsf_cm/years/{y.fy.pk}/export").status_code == 200
