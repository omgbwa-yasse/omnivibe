"""Daily task of module 147: purge of the trash, ended links and shares (RG08, RG11)."""
from django.core.management.base import BaseCommand

from omni.core.models import Entity


class Command(BaseCommand):
    help = "Office: purge the trash, forget ended links and shares."

    def handle(self, *args, **opts):
        from modules.office.services import daily
        from omni.core.activation import is_enabled
        for e in Entity.objects.all():
            if is_enabled("office", e.pk):
                r = daily(e.pk)
                if any(r.values()):
                    self.stdout.write(f"{e}: {r}")
