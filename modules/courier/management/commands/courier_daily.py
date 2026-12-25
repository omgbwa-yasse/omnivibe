"""Daily task of module 93: anonymize old recipients, expiring documents, cash over limit (N02)."""

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Run the daily task of module 93 (courier)."

    def handle(self, *args, **options):
        from modules.courier.services import daily

        self.stdout.write(str(daily()))
