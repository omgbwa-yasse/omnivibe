"""Read-only access to actuals: posted entries of module 25, analytic lines of module 119 when installed."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.apps import apps
from django.db.models import Sum

ZERO = Decimal(0)


def actual(entity_id: int, account_prefix: str, start: dt.date, end: dt.date, section_code: str = "") -> Decimal:
    """Debit − credit of the posted lines whose account starts with the prefix (signed, entity currency).
    With a section, the analytic lines of that section are used instead (module 119)."""
    if section_code:
        if not apps.is_installed("modules.analytic"):
            return ZERO
        from modules.analytic.models import AnalyticLine

        total = AnalyticLine.objects.filter(entity_id=entity_id, section__code=section_code, date__gte=start,
                                            date__lte=end, account_code__startswith=account_prefix
                                            ).aggregate(s=Sum("amount"))["s"]
        return total or ZERO
    from modules.accounting.models import JournalEntry, JournalLine

    agg = JournalLine.objects.filter(entry__entity_id=entity_id, entry__state=JournalEntry.State.POSTED,
                                     entry__date__gte=start, entry__date__lte=end,
                                     account__code__startswith=account_prefix
                                     ).aggregate(d=Sum("debit"), c=Sum("credit"))
    return (agg["d"] or ZERO) - (agg["c"] or ZERO)


def analytic_installed() -> bool:
    return apps.is_installed("modules.analytic")
