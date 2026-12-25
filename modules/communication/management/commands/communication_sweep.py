"""Scheduled task of module 73 (every 15 minutes): late first responses, resolved conversations closed."""

from django.core.management.base import BaseCommand

from omni.core.models import Entity


class Command(BaseCommand):
    help = "Communication sweep: late answers (RG10) and auto-close of resolved conversations (RG11)."

    def handle(self, *args, **opts):
        from modules.communication import services as s

        for entity in Entity.objects.all():
            self.stdout.write(f"{entity}: {s.sweep(entity.id)}")
