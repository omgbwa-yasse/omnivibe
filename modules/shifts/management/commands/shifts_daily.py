from django.core.management.base import BaseCommand

from ...services.scheduled import run_daily


class Command(BaseCommand):
    help = "Daily task of module 78: remind rosters still in draft."

    def handle(self, *args, **opts):
        self.stdout.write(str(run_daily()))
