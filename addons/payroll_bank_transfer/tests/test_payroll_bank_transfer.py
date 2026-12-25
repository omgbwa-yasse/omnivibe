"""Add-on payroll_bank_transfer: RG01–RG05."""
import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import PermissionDenied, ValidationError

from addons.payroll_bank_transfer import services as s
from addons.payroll_bank_transfer.models import TransferBatch
from modules.attendance.tests.conftest import company  # noqa: F401 — fixture reused
from modules.payroll import permissions as P
from modules.payroll.models import PayPeriod, Payslip
from modules.treasury import permissions as TP
from modules.treasury import services as tre
from modules.treasury.models import CashMovement
from omni.testing import PositionFactory, holder

pytestmark = pytest.mark.django_db
START = dt.date(2026, 11, 1)


@pytest.fixture
def w(company):  # noqa: F811
    c = company
    c.boss = holder(PositionFactory(unit=c.finance, title="Responsable paie"), *P.DEFAULT_POSITIONS["payroll_manager"],
                    *TP.ALL)
    c.clerk = holder(PositionFactory(unit=c.finance, title="Gestionnaire"), *P.DEFAULT_POSITIONS["payroll_clerk"])
    c.per = PayPeriod.objects.create(entity=c.hq, starts_on=START, ends_on=dt.date(2026, 11, 30),
                                     payment_date=dt.date(2026, 11, 28), status=PayPeriod.Status.CLOSED)
    for e, net, bank, momo in ((c.alice, "250000", "CM21 10005 00001 12345678901 23", ""),
                               (c.bob, "180000", "CM21 10033 05207 99999999999 11", "+237 677 11 22 33"),
                               (c.carol, "120000", "", "+237 699 44 55 66")):
        e.bank_name, e.bank_account, e.mobile_money = ("Afriland" if bank else ""), bank, momo
        e.save(update_fields=["bank_name", "bank_account", "mobile_money"])
        Payslip.objects.create(entity=c.hq, period=c.per, employee=e, number=f"BP-{e.last_name}", gross=net,
                               deductions=0, net=Decimal(net), employer_charges=0)
    c.bank = tre.create_account(actor=c.boss, entity_id=c.hq.id, code="bq", name="Banque", kind="bank",
                                currency="XAF", opening_date=START, account_number="CM21 10005 00001 00000000001 99",
                                opening_balance="1000000")
    c.momo = tre.create_account(actor=c.boss, entity_id=c.hq.id, code="mm", name="Orange Money", kind="mobile_money",
                                currency="XAF", opening_date=START, opening_balance="500000")
    return c


def test_rg01_rg02_batches_split_and_missing(w):
    w.per.status = PayPeriod.Status.VALIDATED
    w.per.save()
    with pytest.raises(ValidationError):
        s.prepare(actor=w.boss, period=w.per)
    w.per.status = PayPeriod.Status.CLOSED
    w.per.save()
    with pytest.raises(PermissionDenied):
        s.prepare(actor=w.clerk, period=w.per)
    out = s.prepare(actor=w.boss, period=w.per)
    by = {b["channel"]: b for b in out["batches"]}
    assert by["bank"]["count"] == 2 and by["bank"]["total"] == "430000.00"
    assert by["mobile_money"]["count"] == 1 and by["mobile_money"]["total"] == "120000.00"
    assert out["missing"] == [] and out["batches"][0]["reference"] == "Salaire 11/2026"
    w.alice.bank_account = ""
    w.alice.save(update_fields=["bank_account"])
    out = s.prepare(actor=w.boss, period=w.per)                       # RG03: replaced
    assert [m["name"] for m in out["missing"]] == [w.alice.full_name] and TransferBatch.objects.count() == 2


def test_rg04_files_and_masking(w):
    s.prepare(actor=w.boss, period=w.per)
    bank = TransferBatch.objects.get(channel="bank")
    assert s.lines(bank)[0]["account"].startswith("•") and s.lines(bank)[0]["account"].endswith(" 23"[-2:])
    name, mime, content = s.file(bank, actor=w.boss)
    text = content.decode("utf-8-sig")
    assert name == "virements-bank-2026-11.csv" and "CM2110005000011234567890123;250000.00;XAF" in text
    momo = TransferBatch.objects.get(channel="mobile_money")
    assert "237699445566;120000;" in s.file(momo, actor=w.boss)[2].decode("utf-8-sig")
    with pytest.raises(ValidationError):
        s.file(bank, actor=w.boss, fmt="sepa")                          # debtor account first
    s.set_account(actor=w.boss, batch=bank, account=w.bank)
    xml = s.file(bank, actor=w.boss, fmt="sepa")[2].decode()
    assert "pain.001.001.03" in xml and "<NbOfTxs>2</NbOfTxs>" in xml and "<CtrlSum>430000.00</CtrlSum>" in xml
    assert TransferBatch.objects.get(pk=bank.pk).state == "exported"
    with pytest.raises(PermissionDenied):
        s.file(bank, actor=w.clerk)


def test_rg05_execute_records_treasury_once(w):
    s.prepare(actor=w.boss, period=w.per)
    bank = TransferBatch.objects.get(channel="bank")
    with pytest.raises(ValidationError):
        s.execute(actor=w.boss, batch=bank, account=w.momo)              # wrong kind of account
    s.execute(actor=w.boss, batch=bank, account=w.bank)
    s.execute(actor=w.boss, batch=bank, account=w.bank)
    m = CashMovement.objects.get(source="payroll_bank_transfer")
    assert m.amount == Decimal("-430000.00") and m.date == dt.date(2026, 11, 28) and m.account == w.bank
    with pytest.raises(ValidationError):
        s.prepare(actor=w.boss, period=w.per)                           # executed: frozen


def test_api(w):
    from omni.vertical_testing import client

    api = client(w.boss)
    r = api.get(f"/api/v1/payroll_bank_transfer/periods?entity={w.hq.pk}")
    assert r.status_code == 200 and len(r.json()["accounts"]) == 2
    r = api.post(f"/api/v1/payroll_bank_transfer/periods/{w.per.pk}/prepare")
    assert r.status_code == 200, r.content
    bid = next(b["id"] for b in r.json()["batches"] if b["channel"] == "bank")
    f = api.get(f"/api/v1/payroll_bank_transfer/batches/{bid}/file")
    assert f.status_code == 200 and f["Content-Disposition"].endswith('.csv"')
    r = api.post(f"/api/v1/payroll_bank_transfer/batches/{bid}/execute", {"account_id": w.bank.pk}, format="json")
    assert r.status_code == 200 and r.json()["batches"][0]["state"] in ("executed", "draft")
    clerk = client(w.clerk)
    assert clerk.get(f"/api/v1/payroll_bank_transfer/periods?entity={w.hq.pk}").status_code == 403
