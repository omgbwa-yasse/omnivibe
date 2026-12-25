"""Read-only access to posted entries of module 25 (declared dependency). Nothing here writes to accounting."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class PostedLine:
    id: int
    entry_id: str
    entry_number: str
    journal_code: str
    date: dt.date
    account_code: str
    account_kind: str
    label: str
    amount: Decimal          # debit − credit, entity currency


def _rows(qs) -> list[PostedLine]:
    return [PostedLine(id=ln.pk, entry_id=str(ln.entry_id), entry_number=ln.entry.number or "",
                       journal_code=ln.entry.journal.code, date=ln.entry.date, account_code=ln.account.code,
                       account_kind=ln.account.kind, label=ln.label or ln.entry.label,
                       amount=ln.debit - ln.credit) for ln in qs]


def entry_lines(entry_id: str) -> list[PostedLine]:
    from modules.accounting.models import JournalLine

    return _rows(JournalLine.objects.filter(entry_id=entry_id).select_related("entry__journal", "account"))


def line(line_id: int, entity_id: int) -> PostedLine | None:
    from modules.accounting.models import JournalEntry, JournalLine

    qs = JournalLine.objects.filter(pk=line_id, entry__entity_id=entity_id,
                                    entry__state=JournalEntry.State.POSTED).select_related("entry__journal", "account")
    rows = _rows(qs)
    return rows[0] if rows else None


def posted_lines(entity_id: int, start: dt.date | None, end: dt.date | None, kinds: tuple[str, ...] | None,
                 limit: int = 500) -> list[PostedLine]:
    from modules.accounting.models import JournalEntry, JournalLine

    qs = JournalLine.objects.filter(entry__entity_id=entity_id, entry__state=JournalEntry.State.POSTED)
    if start:
        qs = qs.filter(entry__date__gte=start)
    if end:
        qs = qs.filter(entry__date__lte=end)
    if kinds:
        qs = qs.filter(account__kind__in=kinds)
    return _rows(qs.select_related("entry__journal", "account").order_by("-entry__date", "id")[:limit])


def reversed_from(entry_id: str) -> str | None:
    """The original entry when `entry_id` is a reversal, else None."""
    from modules.accounting.models import JournalEntry

    original = JournalEntry.objects.filter(pk=entry_id).values_list("reversal_of_id", flat=True).first()
    return str(original) if original else None
