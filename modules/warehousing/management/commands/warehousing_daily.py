"""Daily task of module 92: expiry alerts (N01), expired stock put in quarantine."""

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Run the daily task of module 92 (third-party warehousing)."

    def handle(self, *args, **options):
        from modules.warehousing.services import daily

        self.stdout.write(str(daily()))
