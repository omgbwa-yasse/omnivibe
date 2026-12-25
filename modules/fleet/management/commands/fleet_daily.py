from django.core.management.base import BaseCommand

from modules.fleet.services.followup import daily


class Command(BaseCommand):
    help = "F13: document, licence and maintenance reminders (module 36). Run once a day."

    def handle(self, *args, **options):
        self.stdout.write(str(daily()))
