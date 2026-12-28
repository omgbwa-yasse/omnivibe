from django.core.management.base import BaseCommand

from modules.visitors.services import anonymise


class Command(BaseCommand):
    help = "Erase the personal fields of visits past the retention period."

    def handle(self, *args, **opts):
        self.stdout.write(f"{anonymise()} visit(s) anonymised")
