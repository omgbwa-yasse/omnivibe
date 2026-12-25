from django.core.management.base import BaseCommand

from modules.field_service.services.interventions import remind_late


class Command(BaseCommand):
    help = "A12: remind dispatchers of late interventions (module 77)."

    def handle(self, *args, **options):
        self.stdout.write(f"reminders: {remind_late()}")
