"""Daily task of module 136: fixity checks due, overdue reading room returns, deposits ending."""
from django.core.management.base import BaseCommand

from omni.core.models import Entity


class Command(BaseCommand):
    help = "Historical archives: fixity checks, overdue returns, deposits ending."

    def handle(self, *args, **opts):
        from modules.historical_archives.services import daily
        for e in Entity.objects.all():
            r = daily(entity_id=e.pk)
            if any(r.values()):
                self.stdout.write(f"{e}: {r}")
