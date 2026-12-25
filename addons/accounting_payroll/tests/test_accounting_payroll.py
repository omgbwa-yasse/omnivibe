"""Add-on accounting_payroll: RG01–RG04."""

from decimal import Decimal

import pytest

from addons.accounting_payroll import services as s
from addons.accounting_payroll.models import Posting
from modules.accounting import services as acc
from modules.accounting.models import FiscalYear, JournalEntry, Ledger
from modules.attendance.tests.conftest import company  # noqa: F401 — fixture reused
from modules.payroll.models import PayItemVersion
from modules.payroll.services import period
from modules.payroll.tests.conftest import month_back, pay  # noqa: F401 — fixtures reused
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


@pytest.fixture
def closed(pay, django_capture_on_commit_callbacks):  # noqa: F811
    acc.install_defaults(entity_id=pay.hq.pk)
    ledger = Ledger.objects.get(entity=pay.hq)
    start = month_back(3)
    if not FiscalYear.objects.filter(ledger=ledger, start__lte=start, end__gte=start).exists():
        acc.open_fiscal_year(actor=None, ledger=ledger, start=start.replace(month=1, day=1))
    per = period.open_period(actor=pay.clerk, entity_id=pay.hq.pk, year=start.year, month=start.month)
    period.calculate(actor=pay.clerk, period=per)
    period.validate(actor=pay.pay_manager, period=per)
    with django_capture_on_commit_callbacks(execute=True):
        period.close(actor=pay.pay_manager, period=per)
    per.refresh_from_db()
    pay.per = per
    return pay


def test_rg01_rg03_posted_at_closing_balanced(closed):
    p = Posting.objects.get(period=closed.per)
    assert p.state == "posted", p.error
    e = JournalEntry.objects.get(pk=p.entry_id)
    lines = list(e.lines.all())
    assert sum(ln.debit for ln in lines) == sum(ln.credit for ln in lines) > 0
    net = sum((ln.credit for ln in lines if ln.account.code == "422"), Decimal(0))
    assert net == sum(sl.net for sl in closed.per.payslips.all())
    assert s.post(closed.per).entry_id == p.entry_id  # no second entry
    assert JournalEntry.objects.filter(source="payroll", source_ref=str(closed.per.pk)).count() == 1


def test_rg04_missing_account_blocks(closed):
    Posting.objects.all().delete()
    JournalEntry.objects.filter(source="payroll").update(source_ref="x")  # simulate a fresh period
    PayItemVersion.objects.filter(item__entity=closed.hq, item__code="IRPP").update(account_credit="")
    p = s.post(closed.per)
    assert p.state == "blocked" and "IRPP" in p.error


def test_api(closed):
    api = client(closed.root)
    r = api.get(f"/api/v1/accounting_payroll/periods?entity={closed.hq.pk}")
    assert r.status_code == 200 and r.json()["items"][0]["state"] == "posted"
    r = api.get(f"/api/v1/accounting_payroll/periods?entity={closed.hq.pk}&preview={closed.per.pk}")
    assert r.json()["preview"]["net_ok"] is True
    assert api.post(f"/api/v1/accounting_payroll/periods/{closed.per.pk}/post", {}, format="json").status_code == 200
    assert client(closed.alice_user).get(f"/api/v1/accounting_payroll/periods?entity={closed.hq.pk}").status_code == 403
