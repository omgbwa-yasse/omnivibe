from django.core.management.base import BaseCommand

from modules.privacy.services.followup import daily


class Command(BaseCommand):
    help = "F11/F12: request and breach alerts, registry reviews, erasure of requesters (module 125). Hourly is fine."

    def handle(self, *args, **options):
        self.stdout.write(str(daily()))
