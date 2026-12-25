from django.core.management.base import BaseCommand

from ...services.scheduled import run_daily


class Command(BaseCommand):
    help = "Daily task of module 32: declaration reminders (N05)."

    def handle(self, *args, **options):
        self.stdout.write(f"{run_daily()} reminder(s)")
