from django.core.management.base import BaseCommand
from django.utils import timezone

from omni.core.models import Entity

from ...services import daily


class Command(BaseCommand):
    help = "Traitement de nuit : dormance, échéances des DAT, ordres permanents, promesses, retards."

    def handle(self, *args, **opts):
        on = timezone.localdate()
        for e in Entity.objects.all():
            self.stdout.write(f"{e}: {daily(entity_id=e.pk, on=on)}")
