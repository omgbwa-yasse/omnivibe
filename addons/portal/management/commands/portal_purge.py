from django.core.management.base import BaseCommand

from addons.portal.services import purge


class Command(BaseCommand):
    help = "Efface les codes et les connexions expirés du portail."

    def handle(self, *args, **options):
        self.stdout.write(f"{purge()} élément(s) effacé(s)")
