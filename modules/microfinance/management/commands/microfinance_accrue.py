from django.core.management.base import BaseCommand
from django.utils import timezone

from omni.core.models import Entity

from ...services import accrue_interest


class Command(BaseCommand):
    help = "F04 — intérêts et frais mensuels de l'épargne (idempotent par mois)."

    def handle(self, *args, **opts):
        on = timezone.localdate()
        n = sum(accrue_interest(entity_id=e.pk, on=on) for e in Entity.objects.all())
        self.stdout.write(f"{n} comptes crédités")
