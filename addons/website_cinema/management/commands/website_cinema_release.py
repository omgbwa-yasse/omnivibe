from django.core.management.base import BaseCommand

from addons.website_cinema.services import release_overdue


class Command(BaseCommand):
    help = "Libère les places des réservations de cinéma non payées dans le délai (RG04)."

    def handle(self, *args, **opts):
        self.stdout.write(f"{release_overdue()} réservation(s) libérée(s)")
