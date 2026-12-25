"""T11 — install the missing default reference data of module 31 (idempotent)."""
from django.core.management.base import BaseCommand

from modules.hr import defaults
from omni.core.models import Entity


class Command(BaseCommand):
    help = "Install the default HR reference data for one entity or all of them."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, help="Entity id (default: every entity)")

    def handle(self, *args, entity=None, **options):
        for e in Entity.objects.filter(pk=entity) if entity else Entity.objects.all():
            self.stdout.write(f"{e.name}: {defaults.install(e.pk)}")
