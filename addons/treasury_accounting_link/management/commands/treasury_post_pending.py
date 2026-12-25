"""Post the treasury movements that have no accounting entry yet (after a set-up fix)."""
from django.core.management.base import BaseCommand

from modules.accounting.models import JournalEntry
from modules.treasury.models import CashMovement

from ...handlers import SOURCE, on_recorded


class Command(BaseCommand):
    help = "Post the treasury movements not yet in the accounting."

    def handle(self, *args, **options):
        done = set(JournalEntry.objects.filter(source=SOURCE).values_list("source_ref", flat=True))
        n = 0
        for m in CashMovement.objects.filter(state="recorded").select_related("account", "category"):
            if str(m.pk) in done:
                continue
            on_recorded("cash_movement.recorded", {
                "movement_id": str(m.pk), "entity_id": m.entity_id, "account_kind": m.account.kind,
                "ledger_account": m.account.ledger_account, "currency": m.account.currency,
                "date": m.date.isoformat(), "amount": str(m.amount), "label": m.label,
                "category_account": m.category.account_code if m.category else "", "counterparty": m.counterparty,
                "reference": m.reference})
            n += 1
        self.stdout.write(f"{n} movement(s) processed.")
