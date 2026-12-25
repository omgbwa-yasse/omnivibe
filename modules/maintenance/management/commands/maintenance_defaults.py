"""T11 — install the default reference lists (idempotent) for one or all entities."""
from django.core.management.base import BaseCommand

from modules.maintenance.defaults import install
from omni.core.models import Entity


class Command(BaseCommand):
    help = "Install the default equipment types and failure codes (never overwrites)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=None)

    def handle(self, *args, entity=None, **options):
        qs = Entity.objects.filter(pk=entity) if entity else Entity.objects.all()
        for e in qs:
            self.stdout.write(f"{e}: {install(e)}")
