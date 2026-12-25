from django.core.management.base import BaseCommand

from addons.workflows_connectors.services import retry_due


class Command(BaseCommand):
    help = "Send again the external actions that failed and are due."

    def handle(self, *args, **options):
        self.stdout.write(f"{retry_due()} action(s) renvoyée(s).")
