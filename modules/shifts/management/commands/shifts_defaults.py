from django.core.management.base import BaseCommand

from omni.core.models import Entity

from ...defaults import install


class Command(BaseCommand):
    help = "Install the idempotent defaults of module 78 (shift types, cycles) for every entity or one."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int)

    def handle(self, *args, entity=None, **opts):
        for e in Entity.objects.filter(pk=entity) if entity else Entity.objects.all():
            self.stdout.write(f"{e.pk}: {install(e.pk)}")
