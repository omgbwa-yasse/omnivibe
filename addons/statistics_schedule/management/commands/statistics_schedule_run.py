from django.core.management.base import BaseCommand

from ...services import run_due


class Command(BaseCommand):
    help = "Send the scheduled statistics that are due."

    def handle(self, *args, **options):
        self.stdout.write(f"{run_due()} envoi(s)")
