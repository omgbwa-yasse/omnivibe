from django.core.management.base import BaseCommand

from addons.garage_appointments.services import remind


class Command(BaseCommand):
    help = "Remind the customers of tomorrow's workshop appointments."

    def handle(self, *args, **opts):
        self.stdout.write(f"{remind()} reminder(s)")
