"""Daily task of module 16: reminders and escalations of waiting steps (RG15)."""
from django.core.management.base import BaseCommand

from omni.core.models import Entity


class Command(BaseCommand):
    help = "Workflows: remind and escalate the waiting steps."

    def handle(self, *args, **opts):
        from modules.workflows.services import daily
        from omni.core.activation import is_enabled
        for e in Entity.objects.all():
            if not is_enabled("workflows", e.pk):
                continue
            r = daily(e.pk)
            if any(r.values()):
                self.stdout.write(f"{e}: {r}")
