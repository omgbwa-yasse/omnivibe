from django.core.management.base import BaseCommand

from addons.privacy_consents.services import expire


class Command(BaseCommand):
    help = "Expire the consents past their validity date."

    def handle(self, *args, **opts):
        self.stdout.write(f"{expire()} consent(s) expired")
