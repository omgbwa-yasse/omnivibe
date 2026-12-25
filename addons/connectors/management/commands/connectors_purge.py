from django.core.management.base import BaseCommand

from addons.connectors.services import purge


class Command(BaseCommand):
    help = "Drop the old calls of the connectors journal."

    def handle(self, *args, **options):
        self.stdout.write(f"{purge()} appel(s) supprimé(s).")
