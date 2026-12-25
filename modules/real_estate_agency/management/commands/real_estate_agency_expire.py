from django.core.management.base import BaseCommand

from modules.real_estate_agency.services import expire_mandates
from omni.core.models import Entity


class Command(BaseCommand):
    help = "Expire the mandates past their end date (module 61)."

    def handle(self, *args, **opts):
        for e in Entity.objects.all():
            self.stdout.write(f"{e}: {expire_mandates(entity_id=e.pk)} expired")
