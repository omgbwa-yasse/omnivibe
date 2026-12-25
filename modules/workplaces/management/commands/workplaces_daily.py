"""Daily task of module 137: expired invitations, spaces past their end, trash purge (RG16, RG17)."""
from django.core.management.base import BaseCommand

from omni.core.models import Entity


class Command(BaseCommand):
    help = "Workplaces: expire invitations, archive finished spaces, purge the trash."

    def handle(self, *args, **opts):
        from modules.workplaces.services import daily
        from omni.core.activation import is_enabled
        for e in Entity.objects.all():
            if is_enabled("workplaces", e.pk):
                r = daily(e.pk)
                if any(r.values()):
                    self.stdout.write(f"{e}: {r}")
