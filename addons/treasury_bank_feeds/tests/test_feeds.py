# ruff: noqa: E501
"""Bank feeds: CAMT.053 read and imported once, wrong account refused, demo feed reconciles, GoCardless (mocked)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal
from unittest import mock

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from addons.treasury_bank_feeds import camt
from addons.treasury_bank_feeds import services as s
from addons.treasury_bank_feeds.models import BankFeed
from modules.treasury import services as svc
from modules.treasury.models import StatementLine
from modules.treasury.tests.conftest import t  # noqa: F401
from omni.core.settings import set_setting
from omni.testing_core import api_as

pytestmark = pytest.mark.django_db

CAMT = b"""<?xml version="1.0" encoding="UTF-8"?>
<Document xmlns="urn:iso:std:iso:20022:tech:xsd:camt.053.001.08"><BkToCstmrStmt><Stmt>
 <Id>STMT-1</Id><Acct><Id><Othr><Id>CM21123456789</Id></Othr></Id></Acct>
 <Bal><Tp><CdOrPrtry><Cd>CLBD</Cd></CdOrPrtry></Tp><Amt Ccy="XAF">1147500</Amt><CdtDbtInd>CRDT</CdtDbtInd></Bal>
 <Ntry><Amt Ccy="XAF">150000</Amt><CdtDbtInd>CRDT</CdtDbtInd><Sts><Cd>BOOK</Cd></Sts>
  <BookgDt><Dt>2026-05-05</Dt></BookgDt><AcctSvcrRef>B-001</AcctSvcrRef>
  <NtryDtls><TxDtls><Refs><EndToEndId>F12</EndToEndId></Refs><RltdPties><Dbtr><Nm>ETS MBARGA &amp; FILS</Nm></Dbtr></RltdPties>
  <RmtInf><Ustrd>Paiement facture F12</Ustrd></RmtInf></TxDtls></NtryDtls></Ntry>
 <Ntry><Amt Ccy="XAF">2500</Amt><CdtDbtInd>DBIT</CdtDbtInd><Sts><Cd>BOOK</Cd></Sts>
  <BookgDt><Dt>2026-05-06</Dt></BookgDt><AcctSvcrRef>B-002</AcctSvcrRef><AddtlNtryInf>FRAIS TENUE DE COMPTE</AddtlNtryInf></Ntry>
 <Ntry><Amt Ccy="XAF">99</Amt><CdtDbtInd>DBIT</CdtDbtInd><Sts><Cd>PDNG</Cd></Sts><BookgDt><Dt>2026-05-07</Dt></BookgDt></Ntry>
</Stmt></BkToCstmrStmt></Document>"""


def test_camt_parse_and_import_once(t):  # noqa: F811
    st = camt.parse(CAMT)
    assert [r["amount"] for r in st["rows"]] == [Decimal("150000"), Decimal("-2500")]
    assert st["rows"][0]["label"] == "ETS MBARGA & FILS — Paiement facture F12" and st["end_balance"] == Decimal("1147500")
    pending = svc.record_movement(actor=t.cashier, account=t.bank, date=dt.date(2026, 5, 4), amount="150000",
                                  label="Facture F12")
    rep = s.import_camt(t.boss, t.bank.pk, CAMT, "mai.xml")
    assert (rep["new"], rep["matched"]) == (2, 1)
    assert StatementLine.objects.get(external_id="B-001").label == "ETS MBARGA & FILS — Paiement facture F12"
    pending.refresh_from_db()
    assert pending.reconciled_at
    assert s.import_camt(t.boss, t.bank.pk, CAMT, "mai.xml")["duplicates"] == 2


def test_camt_of_another_account_or_not_camt_is_refused(t):  # noqa: F811
    t.bank.account_number = "CM99000000000"
    t.bank.save()
    with pytest.raises(ValidationError, match="CM21123456789"):
        s.import_camt(t.boss, t.bank.pk, CAMT, "x.xml")
    with pytest.raises(ValidationError):
        s.import_camt(t.boss, t.bank.pk, b"<Document/>", "x.xml")
    with pytest.raises(ValidationError):
        s.import_camt(t.boss, t.bank.pk, b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><x/>', "x.xml")


def test_demo_feed_imports_and_reconciles(t):  # noqa: F811
    today = timezone.localdate()
    pending = svc.record_movement(actor=t.cashier, account=t.bank, date=today - dt.timedelta(days=2),
                                  amount="42000", label="Remise chèque")
    s.link(t.boss, t.bank.pk, {})
    rep = s.fetch_now(t.boss, t.bank.pk)
    assert rep["new"] >= 1 and rep["matched"] >= 1
    pending.refresh_from_db()
    assert pending.reconciled_at
    again = s.fetch_now(t.boss, t.bank.pk)
    assert again["new"] == 0
    with pytest.raises(ValidationError):
        s.link(t.boss, t.cash.pk, {})            # a till is not a bank account


def test_gocardless_feed(t, monkeypatch):  # noqa: F811
    monkeypatch.setenv("OMNI_GOCARDLESS_SECRET_ID", "id")
    monkeypatch.setenv("OMNI_GOCARDLESS_SECRET_KEY", "key")
    set_setting("treasury_bank_feeds", "provider", "gocardless", actor=t.boss, target_id=t.entity.pk)
    with pytest.raises(ValidationError):
        s.link(t.boss, t.bank.pk, {})
    s.link(t.boss, t.bank.pk, {"external_account": "acc-uuid"})
    today = timezone.localdate().isoformat()
    tok = mock.Mock(status_code=200, json=lambda: {"access": "tok", "access_expires": 86400})
    tx = mock.Mock(status_code=200, json=lambda: {"transactions": {"booked": [
        {"transactionId": "T1", "bookingDate": today, "transactionAmount": {"amount": "-12000.00", "currency": "XAF"},
         "creditorName": "ENEO", "remittanceInformationUnstructured": "Facture électricité"}], "pending": []}})
    with mock.patch("addons.treasury_bank_feeds.providers.requests.post", return_value=tok), \
         mock.patch("addons.treasury_bank_feeds.providers.requests.get", return_value=tx) as get:
        rep = s.fetch_now(t.boss, t.bank.pk)
    assert rep["new"] == 1 and get.call_args.kwargs["headers"]["Authorization"] == "Bearer tok"
    assert StatementLine.objects.get(external_id="T1").label == "ENEO — Facture électricité"
    assert BankFeed.objects.get().last_count == 1


def test_api_upload_and_rights(t):  # noqa: F811
    r = api_as(t.boss).post(f"/api/v1/treasury_bank_feeds/accounts/{t.bank.pk}/camt",
                            {"file": SimpleUploadedFile("mai.xml", CAMT, "application/xml")}, format="multipart")
    assert r.status_code == 200 and r.json()["new"] == 2
    assert api_as(t.cashier).post(f"/api/v1/treasury_bank_feeds/accounts/{t.bank.pk}/fetch").status_code == 403
    assert api_as(t.outsider).get(f"/api/v1/treasury_bank_feeds/accounts?entity={t.entity.pk}").status_code == 403
    assert api_as(t.boss).get(f"/api/v1/treasury_bank_feeds/accounts?entity={t.entity.pk}").json()["accounts"][0]["name"] == "SGC"
