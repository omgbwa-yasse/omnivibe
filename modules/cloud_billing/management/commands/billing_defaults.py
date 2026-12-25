from django.core.management.base import BaseCommand

from modules.cloud_billing.services import install_defaults


class Command(BaseCommand):
    help = "Install the delivered offers, prices (Cameroon launch grid), usage items and taxes (idempotent)."

    def handle(self, *args, **options):
        self.stdout.write(str(install_defaults()))
