from django.core.management.base import BaseCommand

from addons.visitors_preregistration.services import expire


class Command(BaseCommand):
    help = "Expire the invitations not used on their day."

    def handle(self, *args, **opts):
        self.stdout.write(f"{expire()} invitation(s) expired")
