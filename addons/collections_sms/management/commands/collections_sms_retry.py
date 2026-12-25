from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Send again the SMS / WhatsApp collection reminders that failed (no phone yet, provider down)."

    def handle(self, *args, **opts):
        from addons.collections_sms.services import retry_failed

        self.stdout.write(f"{retry_failed()} reminder(s) sent")
