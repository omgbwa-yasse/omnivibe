from django.core.management.base import BaseCommand

from addons.calendar_recurrence.services import extend_all


class Command(BaseCommand):
    help = "Create the next occurrences of every active series."

    def handle(self, *args, **opts):
        self.stdout.write(f"{extend_all()} series extended")
