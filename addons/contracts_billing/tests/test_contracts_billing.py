"""Add-on contracts_billing: RG01–RG05."""

import datetime as dt
from decimal import Decimal

import pytest

from addons.contracts_billing import services as s
from addons.contracts_billing.models import Installment
from modules.contracts import services as cs
from modules.contracts.models import Contract, ContractType
from omni.sector_testing import shop_world
from omni.vertical_testing import client

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(django_capture_on_commit_callbacks):
    w = shop_world()
    w.t = ContractType.objects.create(entity=w.entity, code="maint", name="Maintenance", default_months=12)
    w.c = Contract.objects.create(
        entity=w.entity,
        type=w.t,
        party=w.contact(),
        title="Maintenance ascenseurs",
        amount=Decimal("1000000"),
        start_date=dt.date(2026, 1, 1),
        periodicity="monthly",
    )
    with django_capture_on_commit_callbacks(execute=True):
        cs.sign(w.c)
    return w


def test_rg01_rg02_schedule_on_signature(w):
    items = list(w.c.installments.all())
    assert len(items) == 12 and items[0].due_on == dt.date(2026, 1, 1) and items[-1].period_end == dt.date(2026, 12, 31)
    assert sum(i.amount for i in items) == Decimal("1000000") and items[0].amount == Decimal("83333")


def test_rg04_invoice_due_once(w):
    assert s.run(w.entity.pk, on=dt.date(2026, 3, 15)) == 3
    assert s.run(w.entity.pk, on=dt.date(2026, 3, 15)) == 0
    i = w.c.installments.first()
    assert i.state == "invoiced" and i.invoice.customer_id == w.c.party_id and i.invoice.total == Decimal("83333")


def test_rg03_rg05_reschedule_and_terminate(w, django_capture_on_commit_callbacks):
    s.run(w.entity.pk, on=dt.date(2026, 2, 1))  # 2 invoiced
    s.schedule(Contract.objects.get(pk=w.c.pk))
    assert w.c.installments.filter(state="invoiced").count() == 2 and w.c.installments.count() == 12
    with django_capture_on_commit_callbacks(execute=True):
        cs.terminate(Contract.objects.get(pk=w.c.pk), reason="Fin de collaboration", on=dt.date(2026, 6, 15))
    assert w.c.installments.filter(state="cancelled").count() == 6  # July → December
    assert Installment.objects.filter(contract=w.c, state="planned").count() == 4


def test_api(w):
    from omni.testing import UserFactory

    root = UserFactory(is_superuser=True)
    r = client(root).get(f"/api/v1/contracts_billing/installments?entity={w.entity.pk}")
    assert r.status_code == 200 and len(r.json()["items"]) == 12
    assert client(w.user).get(f"/api/v1/contracts_billing/installments?entity={w.entity.pk}").status_code == 403
    r = client(root).post("/api/v1/contracts_billing/run", {"entity": w.entity.pk}, format="json")
    assert r.status_code == 200
