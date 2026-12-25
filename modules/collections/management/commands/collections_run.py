"""Nightly run of module 126 for every entity (scheduled task `run_dunning`)."""
from django.core.management.base import BaseCommand

from modules.collections import services as svc
from omni.core.models import Entity


class Command(BaseCommand):
    help = "Open collection cases, check promises and generate the reminders due (idempotent for a given day)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int)

    def handle(self, *args, entity=None, **opts):
        qs = Entity.objects.filter(pk=entity) if entity else Entity.objects.all()
        for e in qs:
            stats = svc.run(actor=None, entity_id=e.pk)
            if any(stats.values()):
                self.stdout.write(f"{e.name}: {stats}")
