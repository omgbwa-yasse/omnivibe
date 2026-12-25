from django.core.management.base import BaseCommand

from modules.notifications.services import purge


class Command(BaseCommand):
    help = "A05 — delete read notifications older than the retention period (P03). Run nightly."

    def handle(self, *args, **options):
        self.stdout.write(f"{purge()} notification(s) deleted.")
