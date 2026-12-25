"""Nightly run of module 31: dated transitions then alerts (manifest: scheduled_tasks.daily)."""
from django.core.management.base import BaseCommand

from modules.hr.services import scheduled


class Command(BaseCommand):
    help = "Apply dated HR transitions and send due alerts (idempotent)."

    def handle(self, *args, **options):
        done = scheduled.run_transitions()
        sent = scheduled.run_alerts()
        self.stdout.write(f"transitions={done} alerts={sent}")
