"""RG15 — erase external participants' contact details P13 days after their event (daily, 02:30)."""
from django.core.management.base import BaseCommand

from ...services.calendar import anonymise_external_participants


class Command(BaseCommand):
    help = "Anonymise external participants whose retention period (P13) is over."

    def handle(self, *args, **options):
        self.stdout.write(f"{anonymise_external_participants()} external participant(s) anonymised.")
