"""Add-on treasury_accounting_link: movement → entry, cancellation → reversal, idempotence, fallback account."""
from __future__ import annotations

import datetime as dt

import pytest

from modules.accounting import services as acc
from modules.accounting.models import JournalEntry
from modules.treasury import permissions as TP
from modules.treasury import services as tre
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder

D = dt.date.today()


@pytest.fixture
def setup(db):
    entity = EntityFactory(country="CM", currency="XAF")
    acc.install_defaults(entity_id=entity.id)
    user = holder(PositionFactory(unit=UnitFactory(entity=entity)), *TP.ALL)
    bank = tre.create_account(actor=user, entity_id=entity.id, code="bq", name="Banque", kind="bank",
                              currency="XAF", opening_date=D, ledger_account="521",
                              opening_balance="100000")
    cash = tre.create_account(actor=user, entity_id=entity.id, code="ca", name="Caisse", kind="cash",
                              currency="XAF", opening_date=D)
    return entity, user, bank, cash


def test_movement_posted_and_cancel_reversed(setup, django_capture_on_commit_callbacks):
    entity, user, bank, cash = setup
    with django_capture_on_commit_callbacks(execute=True):
        m = tre.record_movement(actor=user, account=bank, date=D, amount="-2500", label="Frais",
                                category_code="bank_fees")
    entry = JournalEntry.objects.get(source="treasury", source_ref=str(m.pk))
    lines = {ln.account.code: ln for ln in entry.lines.select_related("account")}
    assert entry.state == "posted" and entry.journal.kind == "bank"
    assert lines["521"].credit == 2500 and lines["631"].debit == 2500
    with django_capture_on_commit_callbacks(execute=True):
        tre.cancel_movement(actor=user, movement=m, reason="Erreur")
    assert JournalEntry.objects.filter(reversal_of=entry).exists()


def test_cash_uses_journal_default_and_suspense(setup, django_capture_on_commit_callbacks):
    entity, user, bank, cash = setup
    with django_capture_on_commit_callbacks(execute=True):
        m = tre.record_movement(actor=user, account=cash, date=D, amount="1000", label="Divers")
    entry = JournalEntry.objects.get(source_ref=str(m.pk))
    codes = {ln.account.code: ln for ln in entry.lines.select_related("account")}
    assert entry.journal.kind == "cash" and codes["571"].debit == 1000 and codes["471"].credit == 1000


def test_transfer_goes_through_transfer_account(setup, django_capture_on_commit_callbacks):
    entity, user, bank, cash = setup
    with django_capture_on_commit_callbacks(execute=True):
        tre.record_movement(actor=user, account=bank, date=D, amount="50000", label="Dépôt", category_code="sales",
                            counterparty="Client A")
        tre.request_transfer(actor=user, source=bank, target=cash, date=D, amount="20000")
    assert JournalEntry.objects.filter(source="treasury").count() == 3
    assert JournalEntry.objects.filter(lines__account__code="585").distinct().count() == 2
