from django.core.management.base import BaseCommand

from ...services.scheduled import run_daily


class Command(BaseCommand):
    help = "Daily task of module 128: declaration deadlines, risk reviews, PPE renewals, permits, actions."

    def handle(self, *args, **options):
        self.stdout.write(str(run_daily()))
