import datetime as dt
from decimal import Decimal

import pytest

from addons.legal_accounting import services as s
from addons.legal_accounting.models import Posting
from modules.accounting import services as acc
from modules.accounting.models import FiscalYear, JournalLine, Ledger
from modules.legal.services import matters as svc
from modules.legal.tests.conftest import co  # noqa: F401

pytestmark = pytest.mark.django_db


def _books(ent):
    acc.install_defaults(entity_id=ent.id)
    ledger = Ledger.objects.get(entity=ent)
    year = dt.date.today().year
    if not FiscalYear.objects.filter(ledger=ledger, start=dt.date(year, 1, 1)).exists():
        acc.open_fiscal_year(actor=None, ledger=ledger, start=dt.date(year, 1, 1))


def test_provision_allocated_then_reversed_on_close(co, django_capture_on_commit_callbacks):  # noqa: F811
    _books(co.ent)
    with django_capture_on_commit_callbacks(execute=True):
        m = co.matter(risk="possible", claimed_amount="1000000")
        m = svc.update_matter(actor=co.lawyer, matter=m, changes={"risk": "probable", "provision_amount": "600000"})
    p = Posting.objects.get(matter=m)
    assert p.state == "posted", p.error
    assert p.amount == Decimal("600000")
    lines = JournalLine.objects.filter(entry__source="legal_accounting")
    assert {(ln.account.code, ln.debit, ln.credit) for ln in lines} == {
        ("6911", Decimal("600000.00"), Decimal("0.00")), ("194", Decimal("0.00"), Decimal("600000.00"))}
    with django_capture_on_commit_callbacks(execute=True):
        svc.update_matter(actor=co.lawyer, matter=m, changes={"provision_amount": "400000"})
    assert s.balance(m) == Decimal("400000")
    assert Posting.objects.filter(matter=m).first().amount == Decimal("-200000")


def test_failure_is_kept_and_retried(co, django_capture_on_commit_callbacks):  # noqa: F811
    with django_capture_on_commit_callbacks(execute=True):
        m = co.matter(risk="probable", provision_amount="100000")
    p = Posting.objects.get(matter=m)
    assert p.state == "failed" and p.error
    assert s.balance(m) == 0
    _books(co.ent)
    s.retry(p)
    assert p.state == "posted" and s.balance(m) == Decimal("100000")
