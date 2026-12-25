"""Scheduled task of module 142: stalled opportunities (RG20), overdue activities, targets (R05)."""

from django.core.management.base import BaseCommand

from omni.core.models import Entity


class Command(BaseCommand):
    help = "CRM daily run: stalled opportunities, overdue activities, sales targets."

    def handle(self, *args, **opts):
        from modules.crm import services as s

        for entity in Entity.objects.all():
            result = s.daily(entity.id)
            self.stdout.write(f"{entity}: {result}")
