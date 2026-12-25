"""Daily task of module 49: service reminders due (RG17), expired quotes (RG08)."""
from django.core.management.base import BaseCommand

from omni.core.models import Entity


class Command(BaseCommand):
    help = "Garage: create the service reminders due and expire the quotes past their validity."

    def handle(self, *args, **opts):
        from modules.garage.services import daily
        for e in Entity.objects.all():
            r = daily(entity_id=e.pk)
            if any(r.values()):
                self.stdout.write(f"{e}: {r}")
