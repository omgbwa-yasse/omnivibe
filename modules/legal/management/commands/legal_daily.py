from django.core.management.base import BaseCommand

from modules.legal.services.procedure import daily


class Command(BaseCommand):
    help = "F12: deadline, hearing and review reminders (module 117)."

    def handle(self, *args, **options):
        self.stdout.write(str(daily()))
