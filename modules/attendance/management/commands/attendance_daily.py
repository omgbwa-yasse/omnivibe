"""Nightly run of module 33 (manifest: scheduled_tasks.daily)."""
from django.core.management.base import BaseCommand

from modules.attendance.services import scheduled


class Command(BaseCommand):
    help = "Compute attendance days and send reminders (idempotent)."

    def handle(self, *args, **options):
        self.stdout.write(str(scheduled.run_daily()))
