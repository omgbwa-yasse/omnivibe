from django.core.management.base import BaseCommand

from ...services import run_due


class Command(BaseCommand):
    help = "Run the scheduled AI agents that are due (every 5 minutes)."

    def handle(self, *args, **opts):
        self.stdout.write(f"{run_due()} agent(s) exécuté(s)")
