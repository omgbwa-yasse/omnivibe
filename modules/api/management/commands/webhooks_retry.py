from django.core.management.base import BaseCommand

from modules.api.webhooks import retry_due


class Command(BaseCommand):
    help = "Retry the webhook deliveries whose next attempt is due (run every 5 minutes)."

    def handle(self, *args, **options):
        self.stdout.write(f"{retry_due()} delivery attempt(s).")
