from django.core.management.base import BaseCommand

from modules.internal_audit.services.followup import daily


class Command(BaseCommand):
    help = "F12: action reminders, overdue actions and late responses (module 118)."

    def handle(self, *args, **options):
        self.stdout.write(str(daily()))
