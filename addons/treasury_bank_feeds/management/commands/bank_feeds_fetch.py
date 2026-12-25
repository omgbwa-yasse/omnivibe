from django.core.management.base import BaseCommand

from addons.treasury_bank_feeds.services import fetch_all


class Command(BaseCommand):
    help = "Fetch the new transactions of every bank account linked to a feed."

    def handle(self, *args, **options):
        self.stdout.write(f"{fetch_all()} compte(s) relevé(s).")
