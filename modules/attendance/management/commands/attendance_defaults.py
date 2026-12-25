"""T11 — install the defaults of module 33 for one entity (idempotent)."""
from django.core.management.base import BaseCommand

from modules.attendance import defaults
from omni.core.models import Entity


class Command(BaseCommand):
    help = "Install the missing attendance defaults of an entity."

    def add_arguments(self, parser):
        parser.add_argument("--entity", required=True, help="Entity code")

    def handle(self, *args, **options):
        entity = Entity.objects.get(code=options["entity"])
        self.stdout.write(str(defaults.install(entity.pk)))
