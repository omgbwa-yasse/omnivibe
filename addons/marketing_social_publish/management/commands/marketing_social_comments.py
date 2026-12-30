from django.core.management.base import BaseCommand

from addons.marketing_social_publish.services import refresh


class Command(BaseCommand):
    help = "Read the comments of the recent posts (those the Meta webhook did not bring)."

    def handle(self, *args, **opts):
        n, errors = refresh()
        for e in errors:
            self.stderr.write(e)
        self.stdout.write(f"{n} new comment(s)")
