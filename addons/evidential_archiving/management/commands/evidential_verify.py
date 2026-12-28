from django.core.management.base import BaseCommand

from addons.evidential_archiving.services import NAME, seal_backlog, verify
from omni.core.models import Entity


class Command(BaseCommand):
    help = "Seal the versions not sealed yet, then verify the chain and re-read the stored files."

    def handle(self, *args, **opts):
        for e in Entity.objects.all():
            if NAME not in (e.enabled_modules or []):
                continue
            n = seal_backlog(e.pk)
            c = verify(e.pk)
            self.stdout.write(f"{e.name}: {n} scellé(s), chaîne {'intègre' if c.ok else 'ÉCART'} ({c.checked})")
