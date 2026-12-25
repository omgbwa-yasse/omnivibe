from django.core.management.base import BaseCommand

from addons.documents_sign_qualified.services import refresh_all


class Command(BaseCommand):
    help = "Ask the qualified signature provider where each envelope stands."

    def handle(self, *args, **options):
        self.stdout.write(f"{refresh_all()} enveloppe(s) suivie(s).")
