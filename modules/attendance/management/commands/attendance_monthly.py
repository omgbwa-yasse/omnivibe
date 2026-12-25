"""Monthly run of module 33: accrual, carry-over, expiry, holidays (manifest: scheduled_tasks.monthly)."""
from django.core.management.base import BaseCommand

from modules.attendance.services import scheduled


class Command(BaseCommand):
    help = "Accrue leave, carry over and expire balances (idempotent)."

    def handle(self, *args, **options):
        self.stdout.write(str(scheduled.run_monthly()))
