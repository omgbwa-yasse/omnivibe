"""Add-on stock_valuation_accounting: RG01–RG04."""

from decimal import Decimal

import pytest

from addons.stock_valuation_accounting.models import Posting
from modules.accounting import services as acc
from modules.accounting.models import FiscalYear, JournalEntry, Ledger
from modules.stock import services as st
from modules.stock.models import Warehouse
from omni.sector_testing import shop_world, stock_in

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(django_capture_on_commit_callbacks):
    w = shop_world()
    acc.install_defaults(entity_id=w.entity.pk)
    ledger = Ledger.objects.get(entity=w.entity)
    if not FiscalYear.objects.filter(ledger=ledger).exists():
        from django.utils import timezone

        acc.open_fiscal_year(actor=None, ledger=ledger, start=timezone.localdate().replace(month=1, day=1))
    w.p = w.product()
    w.cap = django_capture_on_commit_callbacks
    return w


def lines(move_pk):
    e = JournalEntry.objects.get(source="stock", source_ref=str(move_pk))
    return {(ln.account.code, ln.debit, ln.credit) for ln in e.lines.select_related("account")}


def test_rg01_in_and_out_at_average_cost(w):
    with w.cap(execute=True):
        m_in = stock_in(w, w.p, 10, cost=100)
    assert lines(m_in.pk) == {("31", Decimal("1000.00"), 0), ("6031", 0, Decimal("1000.00"))}
    with w.cap(execute=True):
        m_out = st.move(entity=w.entity, product=w.p, quantity=4, kind="issue")
    assert lines(m_out.pk) == {("6031", Decimal("400.00"), 0), ("31", 0, Decimal("400.00"))}


def test_rg02_rg03_transfer_ignored_and_idempotent(w):
    with w.cap(execute=True):
        m = stock_in(w, w.p, 5, cost=200)
        van = Warehouse.objects.create(entity=w.entity, code="van", name="Camion", kind="vehicle")
        t = st.move(
            entity=w.entity,
            product=w.p,
            quantity=2,
            kind="transfer",
            source=st.default_warehouse(w.entity),
            destination=van,
        )
    assert not Posting.objects.filter(move=t).exists()
    from addons.stock_valuation_accounting import services as s

    s.post(m)
    assert JournalEntry.objects.filter(source="stock", source_ref=str(m.pk)).count() == 1


def test_rg04_blocked_then_retried(w):
    from addons.stock_valuation_accounting import services as s
    from modules.accounting.models import Account

    Account.objects.filter(ledger__entity=w.entity, code="6031").update(code="6031X")
    with w.cap(execute=True):
        m = stock_in(w, w.p, 1, cost=50)
    assert Posting.objects.get(move=m).state == "blocked"
    Account.objects.filter(ledger__entity=w.entity, code="6031X").update(code="6031")
    assert s.retry(w.entity.pk) == 1 and Posting.objects.get(move=m).state == "posted"
