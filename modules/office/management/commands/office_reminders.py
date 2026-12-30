"""Every five minutes: reminders placed on the notes and documents (N04)."""
from django.core.management.base import BaseCommand

from omni.core.models import Entity


class Command(BaseCommand):
    help = "Office: send the reminders that are due."

    def handle(self, *args, **opts):
        from modules.office.services import remind
        from omni.core.activation import is_enabled
        for e in Entity.objects.all():
            if is_enabled("office", e.pk) and (n := remind(e.pk)):
                self.stdout.write(f"{e}: {n}")
