"""F16 — monthly proposal of step changes by seniority (never applied without approval)."""
from django.core.management.base import BaseCommand

from modules.hr.services import scheduled


class Command(BaseCommand):
    help = "Propose step changes reached by seniority."

    def handle(self, *args, **options):
        self.stdout.write(f"proposed={scheduled.propose_steps()}")
