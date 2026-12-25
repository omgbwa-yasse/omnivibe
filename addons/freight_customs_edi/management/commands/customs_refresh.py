from django.core.management.base import BaseCommand

from addons.freight_customs_edi.services import refresh_all


class Command(BaseCommand):
    help = "Ask the customs system where each sent declaration stands."

    def handle(self, *args, **options):
        self.stdout.write(f"{refresh_all()} déclaration(s) suivie(s).")
