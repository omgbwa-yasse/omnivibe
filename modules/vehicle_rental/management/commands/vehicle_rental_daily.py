"""Daily task of module 63: expire reservations, overdue returns, deposits to release, services due."""

from django.core.management.base import BaseCommand

from omni.core.models import Entity


class Command(BaseCommand):
    help = "Run the daily task of module 63 (vehicle rental) for every entity."

    def handle(self, *args, **options):
        from modules.vehicle_rental.services import daily

        for entity_id in Entity.objects.values_list("pk", flat=True):
            self.stdout.write(f"{entity_id}: {daily(entity_id)}")
