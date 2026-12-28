from django.core.management.base import BaseCommand

from addons.dashboards_export.services import send_due


class Command(BaseCommand):
    help = "Send the PowerPoint / Excel exports that are due today."

    def handle(self, *args, **opts):
        self.stdout.write(f"{send_due()} envoi(s)")
