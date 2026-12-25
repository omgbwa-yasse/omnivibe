from django.core.management.base import BaseCommand

from omni.core.activation import is_enabled
from omni.core.models import Entity

from ...services import run


class Command(BaseCommand):
    help = "Create the recurring tasks that are due (daily)."

    def handle(self, *args, **opts):
        total = sum(run(e.pk) for e in Entity.objects.all() if is_enabled("tasks_recurring", e.pk))
        self.stdout.write(f"{total} tâche(s) créée(s)")
