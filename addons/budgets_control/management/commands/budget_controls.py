"""Nightly management control: raise the budget variance alerts of every entity (RG03)."""

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Raise the budget variance alerts (add-on budgets_control)."

    def handle(self, *args, **options):
        from addons.budgets_control.services import run_controls
        from omni.core.models import Entity

        n = sum(run_controls(entity_id=e) for e in Entity.objects.values_list("pk", flat=True))
        self.stdout.write(f"{n} alert(s) raised")
