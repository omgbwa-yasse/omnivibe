from django.core.management.base import BaseCommand

from omni.core.models import Entity

from ...defaults import install


class Command(BaseCommand):
    help = "Install the default reference data of module 34 (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int)

    def handle(self, *args, entity=None, **opts):
        for e in Entity.objects.filter(pk=entity) if entity else Entity.objects.all():
            self.stdout.write(f"{e.pk} {e}: {install(e.pk)}")
