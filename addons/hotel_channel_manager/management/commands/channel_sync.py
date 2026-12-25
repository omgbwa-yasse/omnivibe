from django.core.management.base import BaseCommand

from addons.hotel_channel_manager.services import sync_all


class Command(BaseCommand):
    help = "Fetch the bookings of the sites and push availability and rates."

    def handle(self, *args, **options):
        self.stdout.write(f"{sync_all()} hôtel(s) synchronisé(s).")
