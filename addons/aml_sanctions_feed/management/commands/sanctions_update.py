from django.core.management.base import BaseCommand

from addons.aml_sanctions_feed.services import update_all


class Command(BaseCommand):
    help = "Download the UN, EU and OFAC sanctions lists for every entity that uses the add-on."

    def handle(self, *args, **options):
        self.stdout.write(f"{update_all()} entité(s) mise(s) à jour.")
