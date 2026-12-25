"""Events of module 25, published once the transaction commits."""
from __future__ import annotations

from django.db import transaction

from omni.events import bus

POSTED = "journal_entry.posted"
REVERSED = "journal_entry.reversed"
PERIOD_CLOSED = "period.closed"
PERIOD_REOPENED = "period.reopened"
YEAR_CLOSED = "fiscal_year.closed"
DEFAULTS_INSTALLED = "accounting.defaults_installed"


def emit(event: str, **payload) -> None:
    transaction.on_commit(lambda: bus.publish(event, payload))
