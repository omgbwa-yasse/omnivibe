from django.core.management.base import BaseCommand

from addons.marketing_social_publish.services import due


class Command(BaseCommand):
    help = "Publish the scheduled social posts whose time has come."

    def handle(self, *args, **opts):
        self.stdout.write(f"{due()} publication(s) processed")
