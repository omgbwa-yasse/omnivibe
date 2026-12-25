"""T11 — default categories, SLA rules and asset types (idempotent)."""
from django.core.management.base import BaseCommand

from modules.helpdesk.defaults import install
from omni.core.models import Entity


class Command(BaseCommand):
    help = "Install the helpdesk defaults (never overwrites)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=None)

    def handle(self, *args, entity=None, **options):
        for e in Entity.objects.filter(pk=entity) if entity else Entity.objects.all():
            self.stdout.write(f"{e}: {install(e)}")
