"""Read-only view of module 25: open customer items (posted, unmatched lines of the receivable accounts).
Credits not yet matched (payments on account) settle the oldest debits first (FIFO)."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from decimal import Decimal

from . import settings as S

ZERO = Decimal("0")


@dataclass
class Item:
    entry_number: str
    date: dt.date
    due: dt.date
    label: str
    open: Decimal


@dataclass
class Account:
    partner_ref: str
    partner_name: str
    balance: Decimal = ZERO
    items: list[Item] = field(default_factory=list)

    def overdue(self, on: dt.date) -> Decimal:
        return sum((i.open for i in self.items if i.due < on), ZERO)

    def oldest_due(self, on: dt.date) -> dt.date | None:
        dues = [i.due for i in self.items if i.due < on and i.open > 0]
        return min(dues) if dues else None


def receivables(entity_id: int, partner_ref: str | None = None) -> dict[str, Account]:
    from modules.accounting.models import JournalLine

    qs = (JournalLine.objects
          .filter(entry__ledger__entity_id=entity_id, entry__state="posted", account__nature="receivable",
                  matching__isnull=True)
          .exclude(partner_ref="")
          .select_related("entry").order_by("entry__date", "id"))
    if prefix := S.account_prefix(entity_id):
        qs = qs.filter(account__code__startswith=prefix)
    if partner_ref:
        qs = qs.filter(partner_ref=partner_ref)
    out: dict[str, Account] = {}
    credits: dict[str, Decimal] = {}
    for ln in qs:
        acc = out.setdefault(ln.partner_ref, Account(ln.partner_ref, ln.partner_name or ln.partner_ref))
        acc.balance += ln.debit - ln.credit
        if ln.debit > 0:
            acc.items.append(Item(ln.entry.number or "", ln.entry.date, ln.due_date or ln.entry.date,
                                  ln.label or ln.entry.label, ln.debit))
        else:
            credits[ln.partner_ref] = credits.get(ln.partner_ref, ZERO) + ln.credit
    for ref, credit in credits.items():                      # FIFO: oldest due first
        for item in sorted(out[ref].items, key=lambda i: i.due):
            used = min(item.open, credit)
            item.open -= used
            credit -= used
            if credit <= 0:
                break
    for acc in out.values():
        acc.items = [i for i in acc.items if i.open > 0]
    return out


def sales_last_days(entity_id: int, on: dt.date, days: int = 90) -> Decimal:
    """Income credited over the period, for the DSO (R02)."""
    from django.db.models import Sum

    from modules.accounting.models import JournalLine

    agg = (JournalLine.objects
           .filter(entry__ledger__entity_id=entity_id, entry__state="posted", account__kind="income",
                   entry__date__gt=on - dt.timedelta(days=days), entry__date__lte=on)
           .aggregate(c=Sum("credit"), d=Sum("debit")))
    return (agg["c"] or ZERO) - (agg["d"] or ZERO)


def paid_since(entity_id: int, partner_ref: str, since: dt.date) -> Decimal:
    """Credits received on the customer accounts from `since` (payments, credit notes), for RG05."""
    from django.db.models import Sum

    from modules.accounting.models import JournalLine

    agg = (JournalLine.objects
           .filter(entry__ledger__entity_id=entity_id, entry__state="posted", account__nature="receivable",
                   partner_ref=partner_ref, entry__date__gte=since)
           .aggregate(c=Sum("credit")))
    return agg["c"] or ZERO


def contact_email(entity_id: int, partner_ref: str, partner_name: str) -> str:
    """Customer email from Contacts (module 9): partner reference = contact id, else same normalized name."""
    from modules.contacts.models import Contact
    from modules.contacts.models.contact import normalize_name

    qs = Contact.objects.filter(entity_id=entity_id, archived_at__isnull=True).exclude(email="")
    c = qs.filter(pk=partner_ref).first() if partner_ref.isdigit() else None
    if c is None and partner_name:
        c = (qs.filter(normalized_name=normalize_name(partner_name)).first()
             or qs.filter(name__iexact=partner_name.strip()).first())
    return c.email if c else ""
