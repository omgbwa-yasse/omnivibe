"""Daily task of module 65: expire quotations, free-time alerts on containers (N01)."""

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Run the daily task of module 65 (freight forwarding)."

    def handle(self, *args, **options):
        from modules.freight_forwarding.services import daily

        self.stdout.write(str(daily()))
