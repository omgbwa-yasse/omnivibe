"""Scheduled task: issue the rent calls of the current period for every entity (idempotent)."""

from django.core.management.base import BaseCommand
from django.utils import timezone

from modules.property_rental.services import issue_all
from omni.core.models import Entity


class Command(BaseCommand):
    help = "Issue the rent calls of the current period (module 48)."

    def handle(self, *args, **opts):
        from django.contrib.auth import get_user_model

        system = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
        for e in Entity.objects.all():
            self.stdout.write(f"{e}: {issue_all(entity_id=e.pk, on=timezone.localdate(), actor=system)} calls")
