from django.core.management.base import BaseCommand

from modules.quality.services.actions import remind_overdue


class Command(BaseCommand):
    help = "A10: remind owners of overdue quality actions (module 38)."

    def handle(self, *args, **options):
        self.stdout.write(f"reminders: {remind_overdue()}")
