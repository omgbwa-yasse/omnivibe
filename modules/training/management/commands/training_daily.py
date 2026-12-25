from django.core.management.base import BaseCommand

from ...services.scheduled import run_daily


class Command(BaseCommand):
    help = "Daily task of module 129: qualification notices and expiries, reminders, follow-up evaluations."

    def handle(self, *args, **options):
        self.stdout.write(str(run_daily()))
