"""Add-on accounting_sycebnl: grants and restricted funds, minimal cash system, resources and uses."""

import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from addons.accounting_sycebnl import services as s
from addons.accounting_sycebnl.models import CashCategory, CashEntry, Grant, GrantMovement
from addons.accounting_sycebnl.workflows import grant_flow
from modules.accounting import services as svc
from modules.accounting.tests.conftest import books  # noqa: F401
from omni.testing import contact
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, world

L = svc.LineIn


@pytest.fixture
def w(db, django_capture_on_commit_callbacks):
    w = world("accounting_sycebnl")
    w.today = timezone.localdate()
    w.grant = Grant.objects.create(
        entity=w.a,
        code="UE-01",
        name="Projet eau potable",
        donor=contact(w.a, "Union européenne", kind="organization"),
        amount=Decimal("1000000"),
        start=w.today - dt.timedelta(days=30),
        end=w.today + dt.timedelta(days=300),
    )
    return w


def mv(w, kind, amount, **kw):
    m = GrantMovement(
        entity=w.a,
        grant=Grant.objects.get(pk=w.grant.pk),
        kind=kind,
        date=w.today,
        amount=Decimal(amount),
        label=kind,
        **kw,
    )
    s.validate_movement(m)
    m.save()
    return m


def test_contract_defaults(w):
    assert_contract("accounting_sycebnl")
    assert_defaults_idempotent("accounting_sycebnl", w.a)


def test_rg01_to_rg04_grant_life(w):
    with pytest.raises(Exception, match="RG01"):
        mv(w, "receipt", "1000")  # not active
    grant_flow.run(w.grant, "activate", actor=w.manager)
    mv(w, "receipt", "600000")
    with pytest.raises(Exception, match="RG01"):
        mv(w, "use", "700000")  # more than received
    with pytest.raises(Exception, match="RG01"):
        mv(w, "receipt", "500000")  # more than granted
    mv(w, "use", "250000", budget_line="Forages")
    mv(w, "use", "50000", budget_line="Formation")
    g = Grant.objects.get(pk=w.grant.pk)
    assert (g.received, g.used) == (Decimal("600000"), Decimal("300000"))
    assert s.carried_forward(g) == 300000
    rep = s.grant_report(g)
    assert rep["rate"] == "30.0" and len(rep["by_line"]) == 2
    assert Decimal(s.dedicated_funds(entity_id=w.a.pk, on=w.today)["total"]) == 300000
    with pytest.raises(Exception, match="RG04"):
        grant_flow.run(g, "close", actor=w.manager)
    mv(w, "refund", "300000")
    assert grant_flow.run(g, "close", actor=w.manager).status == "closed"


def test_rg05_rg06_minimal_cash_system(w):
    fees = CashCategory.objects.get(entity=w.a, code="cotisations")
    rent = CashCategory.objects.get(entity=w.a, code="loyer")

    def entry(cat, amount):
        e = CashEntry(entity=w.a, date=w.today, category=cat, label=cat.name, amount=Decimal(amount))
        s.validate_cash(e)
        e.save()
        return e

    with pytest.raises(Exception, match="RG05"):
        entry(rent, "1000")
    e = entry(fees, "50000")
    assert e.number.startswith(f"SMT-{w.today.year}-")
    entry(rent, "20000")
    st = s.smt_statement(entity_id=w.a.pk, start=w.today.replace(day=1), end=w.today)
    assert [Decimal(x) for x in (st["total_receipts"], st["balance"], st["closing"]["cash"])] == [50000, 30000, 30000]


def test_rg07_resources_and_uses(books):  # noqa: F811
    kw = {"actor": books.chief, "entity_id": books.entity.id, "date": dt.date(2026, 3, 10)}
    svc.post_entry(
        journal_code="OD",
        label="Subvention",
        lines=[L("521", debit=Decimal(500000)), L("706", credit=Decimal(500000))],
        **kw,
    )
    svc.post_entry(
        journal_code="OD",
        label="Loyer",
        lines=[L("622", debit=Decimal(100000)), L("521", credit=Decimal(100000))],
        **kw,
    )
    out = s.resources_and_uses(
        actor=books.chief, entity_id=books.entity.id, start=dt.date(2026, 1, 1), end=dt.date(2026, 12, 31)
    )
    assert Decimal(out["total_resources"]) == 500000
    assert Decimal(out["result"]) == 400000
