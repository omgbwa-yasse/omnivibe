"""N04 and N05 — daily reminders (scheduled 07:00)."""
from django.core.management.base import BaseCommand

from modules.maintenance.services.alerts import daily


class Command(BaseCommand):
    help = "Remind overdue work orders (N04) and warranties ending in 30 days (N05)."

    def handle(self, *args, **options):
        self.stdout.write(str(daily()))
