from django.core.management.base import BaseCommand

from omni.core.models import Entity

from ...services import daily


class Command(BaseCommand):
    help = "Traitement de nuit : prêts en défaut, rappel des séances du lendemain."

    def handle(self, *args, **opts):
        for e in Entity.objects.all():
            self.stdout.write(f"{e}: {daily(entity_id=e.pk)}")
