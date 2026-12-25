from django.core.management.base import BaseCommand

from modules.dashboards.services import daily


class Command(BaseCommand):
    help = "A08–A10: daily indicator snapshots, threshold alerts and purge (module 37)."

    def handle(self, *args, **options):
        self.stdout.write(str(daily.run()))
