from django.core.management.base import BaseCommand

from modules.fleet.defaults import install
from omni.core.models import Entity


class Command(BaseCommand):
    help = "Install the default vehicle and document types of module 36 (idempotent)."

    def handle(self, *args, **options):
        for entity in Entity.objects.all():
            self.stdout.write(f"{entity}: {install(entity)}")
