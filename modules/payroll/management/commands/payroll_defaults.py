from django.core.management.base import BaseCommand

from omni.core.models import Entity

from ...defaults import install


class Command(BaseCommand):
    help = "Install the payroll pack of each entity's country (idempotent)."

    def handle(self, *args, **options):
        for entity in Entity.objects.all():
            counts = install(entity.pk)
            self.stdout.write(f"{entity}: {counts or 'nothing to add'}")
