"""Treasury → accounting. Public interfaces only: accounting.services.post_entry / reverse_entry.

A movement becomes: treasury account (debit if money in) against the category's counterpart account
(suspense account of the pack when the category has none). Journal: the entity's bank journal, or cash journal
for a cash register. Idempotent (source = treasury, source_ref = movement id). A posting failure never blocks
the treasury: it is logged and the movement can be posted later (command `treasury_post_pending`).
"""
from __future__ import annotations

import datetime as dt
import logging
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction

from modules.accounting import services as acc
from modules.accounting import settings as acc_settings
from modules.accounting.models import Journal, JournalEntry

logger = logging.getLogger("omni.treasury_accounting_link")
SOURCE = "treasury"


def _journal(entity_id: int, kind: str) -> Journal:
    wanted = Journal.Kind.CASH if kind == "cash" else Journal.Kind.BANK
    ledger = acc.primary_ledger(entity_id)
    journal = Journal.objects.filter(ledger=ledger, kind=wanted, is_active=True).order_by("code").first()
    if journal is None:
        raise ValidationError({"journal": [f"No active {wanted} journal."]})
    return journal


def lines_for(payload: dict, journal: Journal) -> list[acc.LineIn]:
    amount = Decimal(payload["amount"])
    own = payload.get("ledger_account") or (journal.default_account.code if journal.default_account else "")
    other = payload.get("category_account") or acc_settings.value(payload["entity_id"], "suspense_account")
    if not own or not other:
        raise ValidationError({"account": ["Set the accounting account of the treasury account or category."]})
    label = payload.get("label", "")[:200]
    partner = payload.get("counterparty", "")
    value = abs(amount)
    first = acc.LineIn(account=own, debit=value if amount > 0 else Decimal(0),
                       credit=value if amount < 0 else Decimal(0), label=label)
    second = acc.LineIn(account=other, debit=value if amount < 0 else Decimal(0),
                        credit=value if amount > 0 else Decimal(0), label=label, partner_name=partner)
    return [first, second]


def post_movement(payload: dict) -> JournalEntry:
    journal = _journal(payload["entity_id"], payload.get("account_kind", "bank"))
    return acc.post_entry(actor=None, entity_id=payload["entity_id"], journal_code=journal.code,
                          date=dt.date.fromisoformat(payload["date"]), label=payload.get("label", "")[:200] or "—",
                          lines=lines_for(payload, journal), reference=payload.get("reference", ""),
                          currency=payload.get("currency", ""), source=SOURCE, source_ref=payload["movement_id"])


def on_recorded(event: str, payload: dict) -> None:
    try:
        with transaction.atomic():
            post_movement(payload)
    except (ValidationError, LookupError) as e:
        logger.warning("movement %s not posted: %s", payload.get("movement_id"), e)


def on_cancelled(event: str, payload: dict) -> None:
    entry = JournalEntry.objects.filter(source=SOURCE, source_ref=payload["movement_id"],
                                        reversal_of__isnull=True, state=JournalEntry.State.POSTED).first()
    if entry is None or JournalEntry.objects.filter(reversal_of=entry).exists():
        return
    try:
        with transaction.atomic():
            acc.reverse_entry(actor=None, entry=entry, label=f"Annulation : {payload.get('reason', '')[:150]}")
    except (ValidationError, LookupError) as e:
        logger.warning("movement %s not reversed: %s", payload.get("movement_id"), e)
