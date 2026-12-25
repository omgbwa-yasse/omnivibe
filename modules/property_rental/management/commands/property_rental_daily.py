"""Daily task of module 48: rent calls on the 1st, graduated reminders, deposit and lease-end alerts."""

from django.core.management.base import BaseCommand
from django.utils import timezone


class Command(BaseCommand):
    help = "Run the daily task of module 48 (property rental)."

    def handle(self, *args, **opts):
        from django.contrib.auth import get_user_model

        from modules.property_rental.services import daily
        from omni.core.models import Entity

        system = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
        for e in Entity.objects.all():
            self.stdout.write(f"{e}: {daily(entity_id=e.pk, on=timezone.localdate(), actor=system)}")
