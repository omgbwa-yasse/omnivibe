"""RG07 — anonymize the answers kept past their retention period (scheduled nightly)."""

from django.core.management.base import BaseCommand

from omni.core.models import Entity


class Command(BaseCommand):
    help = "Anonymize expired form answers"

    def handle(self, *args, **opts):
        from modules.forms.services import anonymize_expired

        n = sum(anonymize_expired(entity_id=e.pk) for e in Entity.objects.all())
        self.stdout.write(f"{n} answer(s) anonymized")
