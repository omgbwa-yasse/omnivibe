"""Module 25 — edge cases: chart and journals (F01), fiscal years (F02), drafts (F03), posting rules (RG01–RG07),
matching (RG08), closing guards (RG10), revaluation guards (RG11)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from modules.accounting import permissions as P
from modules.accounting import services as svc
from modules.accounting.models import Account, FiscalYear, Journal, JournalEntry, Period
from modules.accounting.tests.test_accounting import D, L, _sale
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder


def _fields(exc: pytest.ExceptionInfo) -> set[str]:
    return set(exc.value.message_dict)


def test_f01_primary_ledger_missing(db):
    with pytest.raises(ValidationError):
        svc.primary_ledger(EntityFactory().id)


def test_f01_account_lookup_unknown_and_inactive(books):
    with pytest.raises(ValidationError):
        svc.account_by_code(books.ledger, "999999")
    acc = Account.objects.get(ledger=books.ledger, code="701")
    svc.update_account(actor=books.chief, account=acc, is_active=False)
    with pytest.raises(ValidationError):
        svc.account_by_code(books.ledger, "701")


def test_f01_create_account_validation(books):
    make = lambda **kw: svc.create_account(**{"actor": books.chief, "ledger": books.ledger, "code": "411100",  # noqa: E731
                                              "name": "Client X", "kind": "asset", "nature": "receivable",
                                              "parent_code": "411", **kw})
    acc = make()
    assert acc.reconcilable and acc.parent.code == "411"
    assert not make(code="62800", nature="other", parent_code="").reconcilable
    for kw, field in (({"code": "41-1"}, "code"), ({"code": "411100"}, "code"), ({"code": "9", "kind": "x"}, "kind"),
                      ({"code": "9", "nature": "x"}, "nature"), ({"code": "9", "parent_code": "0000"}, "parent_code"),
                      ({"code": "9", "name": " "}, "name")):
        with pytest.raises(ValidationError) as exc:
            make(**kw)
        assert field in _fields(exc)
    with pytest.raises(PermissionDenied):
        svc.create_account(actor=books.clerk, ledger=books.ledger, code="8", name="n", kind="asset")


def test_f01_used_account_number_and_matching_locked(books):
    first, second = _sale(books), _sale(books)
    customer = Account.objects.get(ledger=books.ledger, code="411")
    with pytest.raises(ValidationError):
        svc.update_account(actor=books.chief, account=customer, code="4119")
    rev = svc.reverse_entry(actor=books.chief, entry=second, date=D)
    lines = [second.lines.get(account=customer).pk, rev.lines.get(account=customer).pk]
    svc.reconcile(actor=books.chief, entity_id=books.entity.id, line_ids=lines)
    with pytest.raises(ValidationError):
        svc.update_account(actor=books.chief, account=customer, reconcilable=False)
    assert svc.update_account(actor=books.chief, account=customer, name=" Clients ").name == "Clients"
    assert first.state == "posted"


def test_f01_save_journal(books):
    j = svc.save_journal(actor=books.chief, ledger=books.ledger, code="vt2", name="Ventes export", kind="sale",
                         default_account_code="701")
    assert j.code == "VT2" and j.default_account.code == "701"
    with pytest.raises(ValidationError):
        svc.save_journal(actor=books.chief, ledger=books.ledger, code="VT2", name="x", kind="sale")
    with pytest.raises(ValidationError):
        svc.save_journal(actor=books.chief, ledger=books.ledger, code="X", name="x", kind="nope")
    with pytest.raises(ValidationError):
        svc.save_journal(actor=books.chief, ledger=books.ledger, code="X2", name=" ", kind="sale")
    _sale(books)
    with pytest.raises(ValidationError):
        svc.save_journal(actor=books.chief, ledger=books.ledger, code="VT", name="Ventes", kind="purchase",
                         journal=books.journal("VT"))
    off = svc.save_journal(actor=books.chief, ledger=books.ledger, code="VT2", name="Ventes export", kind="sale",
                           journal=j, is_active=False)
    with pytest.raises(ValidationError):
        svc.create_entry(actor=books.chief, journal=off, date=D, label="x",
                         lines=[L("411", debit=Decimal(1), partner_name="A"), L("701", credit=Decimal(1))])


def test_f02_fiscal_year_rules(books):
    for kw in ({"months": 0}, {"months": 25}, {"start": dt.date(2027, 1, 2)}, {"start": dt.date(2026, 6, 1)}):
        with pytest.raises(ValidationError):
            svc.open_fiscal_year(actor=books.chief, ledger=books.ledger, **{"start": dt.date(2027, 1, 1), **kw})
    short = svc.open_fiscal_year(actor=books.chief, ledger=books.ledger, start=dt.date(2027, 1, 1), months=6)
    assert short.name == "2027-01/2027-06" and short.periods.count() == 6
    assert short.end == dt.date(2027, 6, 30)


def test_f03_rates_and_currency(books):
    with pytest.raises(ValidationError):
        svc.set_rate(actor=books.chief, entity_id=books.entity.id, currency="EURO", date=D, rate="655")
    with pytest.raises(ValidationError):
        svc.set_rate(actor=books.chief, entity_id=books.entity.id, currency="EUR", date=D, rate="0")
    eur = lambda **kw: svc.create_entry(  # noqa: E731
        actor=books.chief, journal=books.journal("VT"), date=D, label="Export", currency=kw.pop("currency", "EUR"),
        lines=[L("411", debit=Decimal(100), partner_name="B"), L("701", credit=Decimal(100))], **kw)
    with pytest.raises(ValidationError):
        eur()                                                           # no rate known
    with pytest.raises(ValidationError):
        eur(rate="-1")
    with pytest.raises(ValidationError):
        eur(currency="XX1")
    entry = eur(rate="655.957")
    assert entry.lines.get(account__code="411").debit == Decimal("65596")


def test_rg01_rg05_rg07_line_checks(books):
    vt = books.journal("VT")
    bad = (
        [L("411", debit=Decimal(1), partner_name="A")],                                          # one line
        [L("411", debit=Decimal(1), credit=Decimal(1), partner_name="A"), L("701", credit=Decimal(1))],
        [L("411", debit=Decimal(10)), L("701", credit=Decimal(10))],                             # RG05 partner
        [L("411", debit=Decimal(10), partner_name="A"), L("701", credit=Decimal(9))],             # RG01
        [L("000", debit=Decimal(10)), L("701", credit=Decimal(10))],                             # RG07
    )
    for lines in bad:
        with pytest.raises(ValidationError):
            svc.create_entry(actor=books.chief, journal=vt, date=D, label="x", lines=lines)
    with pytest.raises(ValidationError):
        svc.create_entry(actor=books.chief, journal=vt, date=D, label=" ", lines=bad[0])
    with pytest.raises(ValidationError):
        svc.create_entry(actor=books.chief, journal=vt, date=dt.date(2030, 1, 1), label="x",
                         lines=[L("411", debit=Decimal(1), partner_name="A"), L("701", credit=Decimal(1))])


def test_f03_update_and_delete_draft(books):
    e = _sale(books, post=False)
    e = svc.update_draft(actor=books.clerk, entry=e, label=" Facture F1 bis ", reference="F1",
                         date=dt.date(2026, 3, 11),
                         lines=[L("411", debit=Decimal(500), partner_name="A"), L("701", credit=Decimal(500))])
    assert (e.label, e.reference, e.date) == ("Facture F1 bis", "F1", dt.date(2026, 3, 11))
    assert e.lines.count() == 2
    svc.post(actor=books.chief, entry=e)
    with pytest.raises(InvalidTransition):
        svc.update_draft(actor=books.clerk, entry=e, label="x")
    with pytest.raises(InvalidTransition):
        svc.delete_draft(actor=books.clerk, entry=e)
    with pytest.raises(InvalidTransition):
        svc.post(actor=books.chief, entry=e)
    d = _sale(books, post=False)
    svc.delete_draft(actor=books.clerk, entry=d)
    assert not JournalEntry.objects.filter(pk=d.pk).exists()


def test_post_entry_public_interface(books):
    with pytest.raises(ValidationError):
        svc.post_entry(actor=None, entity_id=books.entity.id, journal_code="ZZ", date=D, label="x", lines=[])
    kw = {"actor": None, "entity_id": books.entity.id, "journal_code": "VT", "date": D, "label": "Auto",
          "source": "sales.invoice", "source_ref": "INV-1",
          "lines": [L("411", debit=Decimal(10), partner_name="A"), L("701", credit=Decimal(10))]}
    first = svc.post_entry(**kw)
    assert first.state == "posted" and svc.post_entry(**kw).pk == first.pk


def test_f04_reverse_guards(books):
    draft = _sale(books, post=False)
    with pytest.raises(InvalidTransition):
        svc.reverse_entry(actor=books.chief, entry=draft)
    posted = _sale(books)
    with pytest.raises(ValidationError):
        svc.reverse_entry(actor=books.chief, entry=posted, date=D - dt.timedelta(days=1))
    rev = svc.reverse_entry(actor=None, entry=posted, date=D)
    assert rev.state == "posted"
    with pytest.raises(InvalidTransition):
        svc.reverse_entry(actor=books.chief, entry=posted, date=D)


def test_rg08_matching_guards(books):
    a, b = _sale(books), _sale(books)
    customer = lambda e: e.lines.get(account__code="411").pk  # noqa: E731
    sales = lambda e: e.lines.get(account__code="701").pk  # noqa: E731
    for ids in ([customer(a)], [customer(a), sales(a)], [customer(a), customer(b)], [sales(a), sales(b)]):
        with pytest.raises(ValidationError):
            svc.reconcile(actor=books.chief, entity_id=books.entity.id, line_ids=ids)
    with pytest.raises(ValidationError):
        svc.auto_reconcile(actor=books.chief, account=Account.objects.get(ledger=books.ledger, code="701"))


def test_rg03_closed_period_and_year_guards(books):
    fy = FiscalYear.objects.get(ledger=books.ledger, start=dt.date(2026, 1, 1))
    _sale(books, post=False)
    with pytest.raises(ValidationError):
        svc.close_fiscal_year(actor=books.chief, fiscal_year=fy)
    JournalEntry.objects.filter(ledger=books.ledger, state="draft").delete()
    svc.open_fiscal_year(actor=books.chief, ledger=books.ledger, start=dt.date(2025, 1, 1))
    with pytest.raises(ValidationError):                         # the previous year is still open
        svc.close_fiscal_year(actor=books.chief, fiscal_year=fy)


def test_rg10_needs_special_journals(books):
    fy = FiscalYear.objects.get(ledger=books.ledger, start=dt.date(2026, 1, 1))
    Journal.objects.filter(ledger=books.ledger, kind=Journal.Kind.OPENING).update(is_active=False)
    with pytest.raises(ValidationError):
        svc.close_fiscal_year(actor=books.chief, fiscal_year=fy)


def test_rg03_entry_in_closed_period(books):
    period = Period.objects.get(fiscal_year__ledger=books.ledger, start=dt.date(2026, 3, 1))
    svc.close_period(actor=books.chief, period=period)
    with pytest.raises(ValidationError):
        _sale(books, post=False)


def test_rg10_rg11_without_pack_accounts_are_required(db):
    """Without a country pack nothing falls back: P05–P08 must be set by the entity."""
    entity = EntityFactory(country="ZZ", currency="USD")
    svc.install_defaults(entity_id=entity.id)
    ledger = svc.primary_ledger(entity.id)
    chief = holder(PositionFactory(unit=UnitFactory(entity=entity)), *P.ALL)
    fy = svc.open_fiscal_year(actor=chief, ledger=ledger, start=dt.date(2020, 1, 1))
    with pytest.raises(ValidationError):
        svc.close_fiscal_year(actor=chief, fiscal_year=fy)
    with pytest.raises(ValidationError):
        svc.revalue(actor=chief, ledger=ledger, on=D)
