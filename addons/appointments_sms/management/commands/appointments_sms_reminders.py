from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Send the appointment reminders that are due (P02 hours before the start)."

    def handle(self, *args, **opts):
        from addons.appointments_sms.services import due_reminders

        self.stdout.write(f"{due_reminders()} reminder(s) sent")
