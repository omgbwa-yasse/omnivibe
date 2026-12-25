from django.core.management.base import BaseCommand

from omni.core.models import Entity

from ...services import daily


class Command(BaseCommand):
    help = "Rappels quotidiens : délais et identifications à renouveler."

    def handle(self, *args, **opts):
        for e in Entity.objects.all():
            self.stdout.write(f"{e}: {daily(entity_id=e.pk)}")
