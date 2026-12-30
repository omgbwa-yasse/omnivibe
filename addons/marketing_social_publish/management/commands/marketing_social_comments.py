from django.core.management.base import BaseCommand

from addons.marketing_social_publish.connect import warn_expiring
from addons.marketing_social_publish.services import refresh


class Command(BaseCommand):
    help = "Read the comments of the recent posts and warn of the authorisations about to end."

    def handle(self, *args, **opts):
        warn_expiring()
        n, errors = refresh()
        for e in errors:
            self.stderr.write(e)
        self.stdout.write(f"{n} new comment(s)")
