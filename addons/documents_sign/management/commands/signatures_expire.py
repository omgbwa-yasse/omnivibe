from django.core.management.base import BaseCommand

from addons.documents_sign.services import expire_old


class Command(BaseCommand):
    help = "Passe en « expirée » les demandes de signature dont le délai est dépassé."

    def handle(self, *args, **options):
        self.stdout.write(f"{expire_old()} demande(s) expirée(s)")
