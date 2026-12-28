from django.core.management.base import BaseCommand

from addons.rental_gps.services import purge


class Command(BaseCommand):
    help = "Delete the GPS positions past the retention period."

    def handle(self, *args, **opts):
        self.stdout.write(f"{purge()} position(s) deleted")
