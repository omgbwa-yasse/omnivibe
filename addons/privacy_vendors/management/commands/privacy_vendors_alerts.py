from django.core.management.base import BaseCommand

from addons.privacy_vendors.services import alerts


class Command(BaseCommand):
    help = "Flag processors whose agreement ended or whose security review is late."

    def handle(self, *args, **opts):
        self.stdout.write(f"{alerts()} processor(s) need attention")
