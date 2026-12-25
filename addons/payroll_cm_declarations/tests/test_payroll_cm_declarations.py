"""Add-on payroll_cm_declarations: RG01–RG04."""

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from addons.payroll_cm_declarations import services as s
from modules.attendance.tests.conftest import company  # noqa: F401 — fixture reused
from modules.payroll import permissions as P
from modules.payroll.models import Declaration, DeclarationType, PayPeriod
from omni.core.permissions import PermissionDenied
from omni.testing import PositionFactory, holder
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db
COLS = ["B:BRUT", "I:IRPP", "I:PVID", "E:PVID"]


@pytest.fixture
def w(company):  # noqa: F811
    c = company
    c.boss = holder(PositionFactory(unit=c.finance, title="Responsable paie"), *P.DEFAULT_POSITIONS["payroll_manager"])
    c.dipe = DeclarationType.objects.create(entity=c.hq, code="DIPE", name="DIPE", columns=COLS)
    c.decls = []
    for month in (10, 11):
        per = PayPeriod.objects.create(
            entity=c.hq,
            starts_on=dt.date(2026, month, 1),
            ends_on=dt.date(2026, month, 28),
            payment_date=dt.date(2026, month, 28),
            status=PayPeriod.Status.CLOSED,
        )
        rows = [
            {
                "number": "A1",
                "name": "Alice",
                "social_number": "111",
                "B:BRUT": "300000",
                "I:IRPP": "20000",
                "I:PVID": "12600",
                "E:PVID": "12600",
            },
            {
                "number": "B2",
                "name": "Bob",
                "social_number": "222",
                "B:BRUT": "200000",
                "I:IRPP": "8000",
                "I:PVID": "8400",
                "E:PVID": "8400",
            },
        ]
        totals = {"B:BRUT": "500000", "I:IRPP": "28000", "I:PVID": "21000", "E:PVID": "21000"}
        c.decls.append(
            Declaration.objects.create(
                entity=c.hq,
                period=per,
                declaration_type=c.dipe,
                due_on=dt.date(2026, month + 1, 15),
                columns=COLS,
                rows=rows,
                totals=totals,
            )
        )
    return c


def test_rg01_rg03_board_amount_and_late(w):
    b = s.board(w.hq.id, 2026)
    assert [Decimal(r["amount_due"]) for r in b["items"]] == [70000, 70000]  # bases excluded
    assert b["late"] == 2 and Decimal(b["due"]) == 140000


def test_rg02_file_then_pay(w):
    d = w.decls[0]
    with pytest.raises(ValidationError):
        s.pay(actor=w.boss, declaration=d, amount="70000", receipt="Q1")
    with pytest.raises(PermissionDenied):
        s.file(actor=w.manager, declaration=d, reference="DEP-1")
    f = s.file(actor=w.boss, declaration=d, reference="DEP-1", filed_on="2026-11-10")
    d.refresh_from_db()
    assert f.state == "filed" and d.filed_at
    with pytest.raises(ValidationError):
        s.file(actor=w.boss, declaration=d, reference="DEP-2")
    f = s.pay(actor=w.boss, declaration=d, amount="", receipt="Q-778")
    assert f.state == "paid" and f.paid_amount == Decimal("70000")
    assert s.board(w.hq.id, 2026)["late"] == 1


def test_rg04_annual_summary(w):
    a = s.annual(w.hq.id, 2026)
    assert a["months"] == 2 and [r["name"] for r in a["rows"]] == ["Alice", "Bob"]
    assert a["rows"][0]["I:IRPP"] == "40000" and a["rows"][0]["months"] == 2
    assert a["totals"]["B:BRUT"] == "1000000"


def test_api(w):
    api = client(w.boss)
    r = api.get(f"/api/v1/payroll_cm_declarations/board?entity={w.hq.id}&year=2026")
    assert r.status_code == 200 and r.json()["can_act"] is True
    d = w.decls[1]
    r = api.post(f"/api/v1/payroll_cm_declarations/declarations/{d.pk}/file", {"reference": ""}, format="json")
    assert r.status_code == 422
    r = api.post(f"/api/v1/payroll_cm_declarations/declarations/{d.pk}/file", {"reference": "DEP-9"}, format="json")
    assert r.status_code == 200 and r.json()["state"] == "filed"
    r = api.get(f"/api/v1/payroll_cm_declarations/annual?entity={w.hq.id}&year=2026&format=csv")
    assert r.status_code == 200 and "Alice" in r.content.decode()
    assert client(w.alice_user).get(f"/api/v1/payroll_cm_declarations/board?entity={w.hq.id}").status_code == 403
