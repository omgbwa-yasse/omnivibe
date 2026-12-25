from django.core.management.base import BaseCommand

from addons.calendar_sync.services import sync_all


class Command(BaseCommand):
    help = "Two-way sync of the linked outside calendars."

    def handle(self, *args, **options):
        self.stdout.write(f"{sync_all()} agenda(s) synchronisé(s).")
