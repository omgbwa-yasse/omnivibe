"""Collection agent: snapshot of the members, deposits and repayments noted offline, applied once."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal as D

import pytest
from django.utils import timezone

from modules.microfinance.models import CashSession, Repayment, SavingsTransaction
from modules.microfinance.tests.test_microfinance import disbursed, w  # noqa: F401 — fixture
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


def ago(minutes):
    return (timezone.now() - dt.timedelta(minutes=minutes)).isoformat()


def sync(user, w, ops):  # noqa: F811
    return client(user).post("/api/v1/offline/microfinance/sync", {"entity": w.a.pk, "operations": ops},
                             format="json").json()["results"]


def test_snapshot_lists_members_accounts_and_loans(w):  # noqa: F811
    o = disbursed(w, months=6)
    body = client(w.manager).get(f"/api/v1/offline/microfinance/snapshot?entity={w.a.pk}").json()
    m = next(x for x in body["members"] if x["id"] == str(w.member.pk))
    assert m["accounts"][0]["number"] == w.acc.number
    assert m["loans"][0]["number"] == o.number and D(m["loans"][0]["next_amount"]) > 0
    assert body["session_open"] is True


def test_round_of_collection_applied_once(w):  # noqa: F811
    o = disbursed(w, months=6)
    w.acc.refresh_from_db()
    before = w.acc.balance
    ops = [{"id": "dep-1", "kind": "deposit", "at": ago(40),
            "data": {"account": str(w.acc.pk), "amount": "25000", "receipt": "R-AB12-0001"}},
           {"id": "rep-1", "kind": "repay", "at": ago(30),
            "data": {"loan": str(o.pk), "amount": "50000", "receipt": "R-AB12-0002"}}]
    res = sync(w.manager, w, ops)
    assert [x["status"] for x in res] == ["applied", "applied"], res
    w.acc.refresh_from_db()
    assert w.acc.balance == before + 25000
    assert SavingsTransaction.objects.filter(reference="R-AB12-0001").count() == 1
    assert Repayment.objects.filter(loan=o).count() == 1
    again = sync(w.manager, w, ops)
    assert all(x.get("duplicate") for x in again)
    assert Repayment.objects.filter(loan=o).count() == 1


def test_closed_cash_session_refuses_with_reason(w):  # noqa: F811
    CashSession.objects.filter(pk=w.session.pk).update(status="closed")
    res = sync(w.manager, w, [{"id": "dep-2", "kind": "deposit", "at": ago(5),
                               "data": {"account": str(w.acc.pk), "amount": "1000"}}])
    assert res[0]["status"] == "refused" and res[0]["error"]
