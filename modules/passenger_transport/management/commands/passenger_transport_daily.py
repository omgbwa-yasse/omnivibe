"""Daily task of module 64: trips from the timetables, expired holds, uncollected parcels, late complaints."""

from django.core.management.base import BaseCommand

from omni.core.models import Entity


class Command(BaseCommand):
    help = "Run the daily task of module 64 (passenger transport) for every entity."

    def handle(self, *args, **options):
        from modules.passenger_transport.services import daily

        for entity_id in Entity.objects.values_list("pk", flat=True):
            self.stdout.write(f"{entity_id}: {daily(entity_id)}")
