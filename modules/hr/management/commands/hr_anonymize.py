"""RG32 — anonymisation of former employees after the retention periods (P17, P18)."""
from django.core.management.base import BaseCommand

from modules.hr.services import scheduled


class Command(BaseCommand):
    help = "Anonymise the files of former employees past their retention period."

    def handle(self, *args, **options):
        self.stdout.write(f"anonymised={scheduled.run_privacy()}")
