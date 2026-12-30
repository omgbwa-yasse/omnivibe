"""Daily task of module 148: deadlines, late documents, expiring certificates and guarantees (N03–N08)."""
from django.core.management.base import BaseCommand

from omni.core.models import Entity


class Command(BaseCommand):
    help = "Public tenders: alerts on deadlines and expiries."

    def handle(self, *args, **opts):
        from modules.public_tenders.services import daily
        from omni.core.activation import is_enabled
        for e in Entity.objects.all():
            if is_enabled("public_tenders", e.pk):
                r = daily(e.pk)
                if any(r.values()):
                    self.stdout.write(f"{e}: {r}")
