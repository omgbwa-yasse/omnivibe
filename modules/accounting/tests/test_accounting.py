"""Module 25 — defaults (T11), entries (RG01–RG07), matching (RG08), closing (RG09–RG10), currency (RG11),
reports, rights and isolation, API."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from modules.accounting import permissions as P
from modules.accounting import reports
from modules.accounting import services as svc
from modules.accounting.models import Account, FiscalYear, JournalEntry, Ledger
from omni.core.configuration import status
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.events import bus
from omni.testing import EntityFactory, PositionFactory, UnitFactory, UserFactory, holder
from omni.testing_core import api_as

L = svc.LineIn
D = dt.date(2026, 3, 10)




def _sale(b, amount=119250, actor=None, partner="Client A", date=D, post=True):
    e = svc.create_entry(actor=actor or b.chief, journal=b.journal("VT"), date=date, label="Facture F1", lines=[
        L("411", debit=Decimal(amount), partner_name=partner),
        L("701", credit=Decimal(100000)),
        L("4431", credit=Decimal(amount - 100000), tax_code="tva", tax_base=Decimal(100000))])
    return svc.post(actor=b.chief, entry=e) if post else e


def test_defaults_from_pack_idempotent(books):
    assert books.ledger.framework == "syscohada_revised" and books.ledger.currency == "XAF"
    assert Account.objects.get(ledger=books.ledger, code="411").reconcilable
    assert svc.install_defaults(entity_id=books.entity.id) == {"ledgers": 0, "accounts": 0, "journals": 0,
                                                              "fiscal_years": 0}
    assert all(c.ok for c in status("accounting", books.entity.id))


def test_france_pack_needs_no_code(db):
    e = EntityFactory(country="FR", currency="EUR")
    svc.install_defaults(entity_id=e.id)
    ledger = Ledger.objects.get(entity=e)
    assert ledger.framework == "pcg" and Account.objects.filter(ledger=ledger, code="44571").exists()


def test_rg01_rg04_post_numbers_and_event(books, django_capture_on_commit_callbacks):
    seen = []
    bus.subscribe("journal_entry.posted", lambda ev, p: seen.append(p))
    with django_capture_on_commit_callbacks(execute=True):
        e1, e2 = _sale(books), _sale(books)
    assert (e1.number, e2.number) == ("VT-2026-00001", "VT-2026-00002")
    assert seen[-1]["number"] == "VT-2026-00002" and seen[-1]["total"] == "119250"
    with pytest.raises(ValidationError):
        svc.create_entry(actor=books.chief, journal=books.journal("OD"), date=D, label="X",
                         lines=[L("571", debit=Decimal(10)), L("701", credit=Decimal(9))])


def test_rg02_posted_is_immutable_and_reversed_once(books):
    e = _sale(books)
    with pytest.raises(InvalidTransition):
        svc.update_draft(actor=books.chief, entry=e, label="Autre")
    with pytest.raises(InvalidTransition):
        svc.delete_draft(actor=books.chief, entry=e)
    rev = svc.reverse_entry(actor=books.chief, entry=e, date=D)
    assert rev.state == "posted" and rev.reversal_of == e
    assert sum(ln.debit for ln in rev.lines.all()) == sum(ln.credit for ln in e.lines.all())
    with pytest.raises(InvalidTransition):
        svc.reverse_entry(actor=books.chief, entry=e, date=D)


def test_rg03_closed_period_and_outside_year(books):
    period = books.ledger.fiscal_years.get(start=dt.date(2026, 1, 1)).periods.get(start=dt.date(2026, 3, 1))
    draft = _sale(books, post=False)
    with pytest.raises(ValidationError):
        svc.close_period(actor=books.chief, period=period)                     # RG09 draft left
    svc.post(actor=books.chief, entry=draft)
    svc.close_period(actor=books.chief, period=period)
    with pytest.raises(ValidationError):
        _sale(books)
    with pytest.raises(ValidationError):
        _sale(books, date=dt.date(2031, 1, 1))
    svc.reopen_period(actor=books.chief, period=period)
    assert _sale(books).state == "posted"


def test_rg05_rg07_lines(books):
    with pytest.raises(ValidationError):
        svc.create_entry(actor=books.chief, journal=books.journal("VT"), date=D, label="X",
                         lines=[L("411", debit=Decimal(10)), L("701", credit=Decimal(10))])    # no partner
    with pytest.raises(ValidationError):
        svc.create_entry(actor=books.chief, journal=books.journal("OD"), date=D, label="X",
                         lines=[L("999", debit=Decimal(10)), L("701", credit=Decimal(10))])
    with pytest.raises(ValidationError):
        svc.create_entry(actor=books.chief, journal=books.journal("OD"), date=D, label="X",
                         lines=[L("571", debit=Decimal(10), credit=Decimal(10)), L("701", credit=Decimal(0))])


def test_rg06_separation_of_duties(books):
    set_setting("accounting", "posting.require_other_validator", True, actor=UserFactory(is_superuser=True),
                target_id=books.entity.id)
    draft = _sale(books, actor=books.chief, post=False)
    with pytest.raises(PermissionDenied):
        svc.post(actor=books.chief, entry=draft)
    other = holder(PositionFactory(unit=UnitFactory(entity=books.entity)), P.POST)
    assert svc.post(actor=other, entry=draft).state == "posted"
    pending = svc.post_entry(actor=books.chief, entity_id=books.entity.id, journal_code="OD", date=D, label="X",
                             lines=[L("571", debit=Decimal(5)), L("701", credit=Decimal(5))])
    assert pending.state == "draft"


def test_rights_and_isolation(books):
    with pytest.raises(PermissionDenied):
        _sale(books, actor=books.auditor)
    draft = _sale(books, actor=books.clerk, post=False)
    with pytest.raises(PermissionDenied):
        svc.post(actor=books.clerk, entry=draft)
    with pytest.raises(PermissionDenied):
        svc.post(actor=books.outsider, entry=draft)


def test_post_entry_is_idempotent_for_other_modules(books):
    kw = {"actor": None, "entity_id": books.entity.id, "journal_code": "CA", "date": D, "label": "Recette",
          "lines": [L("571", debit=Decimal(500)), L("706", credit=Decimal(500))], "source": "treasury",
          "source_ref": "m-1"}
    a, b = svc.post_entry(**kw), svc.post_entry(**kw)
    assert a.pk == b.pk and a.state == "posted"


def test_rg08_matching(books):
    invoice = _sale(books)
    pay = svc.create_entry(actor=books.chief, journal=books.journal("BQ"), date=D, label="Règlement F1", lines=[
        L("521", debit=Decimal(119250)), L("411", credit=Decimal(119250), partner_name="Client A")])
    svc.post(actor=books.chief, entry=pay)
    lines = [ln.pk for e in (invoice, pay) for ln in e.lines.filter(account__code="411")]
    with pytest.raises(ValidationError):
        svc.reconcile(actor=books.chief, entity_id=books.entity.id, line_ids=lines[:1])
    rec = svc.reconcile(actor=books.chief, entity_id=books.entity.id, line_ids=lines)
    assert reports.partner_balance(Account.objects.get(ledger=books.ledger, code="411"), D)["rows"] == []
    svc.unreconcile(actor=books.chief, matching=rec)
    assert svc.auto_reconcile(actor=books.chief, account=Account.objects.get(ledger=books.ledger, code="411")) == 1


def test_reports(books):
    _sale(books)
    tb = reports.trial_balance(books.ledger, dt.date(2026, 1, 1), dt.date(2026, 12, 31))
    assert tb["balanced"] and tb["totals"]["debit"] == "119250"
    inc = reports.statement(books.ledger, "income_statement", dt.date(2026, 1, 1), dt.date(2026, 12, 31))
    assert next(x for x in inc["lines"] if x["code"] == "TA")["amount"] == "100000"
    bs = reports.statement(books.ledger, "balance_sheet", dt.date(2026, 1, 1), dt.date(2026, 12, 31))
    assert bs["totals"]["asset"] == bs["totals"]["liability"] == "119250"
    taxes = reports.tax_report(books.ledger, dt.date(2026, 1, 1), dt.date(2026, 12, 31))
    assert taxes["collected"] == "19250" and taxes["rows"][0]["base"] == "100000"
    gl = reports.general_ledger(Account.objects.get(ledger=books.ledger, code="411"), D, D)
    assert gl["closing"] == "119250"
    assert "VT-2026-00001" in reports.export_csv(books.ledger, D, D)


def test_rg10_year_end_closing(books):
    _sale(books)
    fy = FiscalYear.objects.get(ledger=books.ledger, start=dt.date(2026, 1, 1))
    svc.close_fiscal_year(actor=books.chief, fiscal_year=fy)
    fy.refresh_from_db()
    assert fy.state == "closed" and not fy.periods.filter(state="open").exists()
    opening = JournalEntry.objects.get(ledger=books.ledger, kind="opening")
    assert opening.date == dt.date(2027, 1, 1)
    by_code = {ln.account.code: ln for ln in opening.lines.select_related("account")}
    assert by_code["131"].credit == Decimal(100000) and by_code["411"].partner_name == "Client A"
    with pytest.raises(InvalidTransition):
        svc.reopen_period(actor=books.chief, period=fy.periods.first())
    with pytest.raises(InvalidTransition):
        svc.close_fiscal_year(actor=books.chief, fiscal_year=fy)


def test_rg11_foreign_currency_and_revaluation(books):
    svc.set_rate(actor=books.chief, entity_id=books.entity.id, currency="EUR", date=dt.date(2026, 3, 1),
                 rate="655.957")
    e = svc.create_entry(actor=books.chief, journal=books.journal("VT"), date=D, label="Export", currency="EUR",
                         lines=[L("411", debit=Decimal(100), partner_name="Client EU"),
                                L("701", credit=Decimal(100))])
    svc.post(actor=books.chief, entry=e)
    assert e.lines.get(account__code="411").debit == Decimal(65596)          # XAF has no decimals
    svc.set_rate(actor=books.chief, entity_id=books.entity.id, currency="EUR", date=dt.date(2026, 3, 31),
                 rate="660")
    rev = svc.revalue(actor=books.chief, ledger=books.ledger, on=dt.date(2026, 3, 31))
    assert rev is not None and rev.lines.get(account__code="776").credit == Decimal(404)
    assert svc.revalue(actor=books.chief, ledger=books.ledger, on=dt.date(2026, 3, 31)) is None
    with pytest.raises(ValidationError):
        svc.create_entry(actor=books.chief, journal=books.journal("VT"), date=D, label="X", currency="USD",
                         lines=[L("411", debit=Decimal(1), partner_name="Y"), L("701", credit=Decimal(1))])


def test_api(books):
    c = api_as(books.chief)
    r = c.post(f"/api/v1/accounting/entries?entity={books.entity.id}", {
        "journal": "VT", "date": "2026-03-10", "label": "Facture", "post": True, "lines": [
            {"account": "411", "debit": "1000", "partner_name": "Client"}, {"account": "701", "credit": "1000"}]},
        format="json")
    assert r.status_code == 201 and r.json()["state"] == "posted"
    eid = r.json()["id"]
    assert c.get(f"/api/v1/accounting/entries/{eid}").json()["lines"][0]["account"] == "411"
    assert c.post(f"/api/v1/accounting/entries/{eid}/reverse", {"date": "2026-03-11"},
                  format="json").status_code == 201
    assert c.delete(f"/api/v1/accounting/entries/{eid}").status_code == 409
    listing = c.get(f"/api/v1/accounting/entries?entity={books.entity.id}&journal=VT").json()
    assert listing["total"] == 2
    tb = c.get(f"/api/v1/accounting/reports/trial-balance?entity={books.entity.id}&start=2026-01-01"
               f"&end=2026-12-31").json()
    assert tb["balanced"]
    assert c.get(f"/api/v1/accounting/setup?entity={books.entity.id}").json()["ledgers"][0]["code"] == "main"
    assert c.get(f"/api/v1/accounting/export.csv?entity={books.entity.id}").status_code == 200
    assert api_as(books.outsider).get(f"/api/v1/accounting/entries?entity={books.entity.id}").status_code == 403
