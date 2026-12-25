from django.core.management.base import BaseCommand

from addons.payments_card.services import refresh_pending


class Command(BaseCommand):
    help = "Read back the card checkouts still open at the provider."

    def handle(self, *args, **options):
        self.stdout.write(f"{refresh_pending()} paiement(s) par carte terminé(s).")
