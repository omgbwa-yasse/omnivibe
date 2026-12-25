from django.core.management.base import BaseCommand

from addons.notifications_sms_whatsapp.services import retry_failed


class Command(BaseCommand):
    help = "Renvoie les SMS / WhatsApp en échec des dernières 24 h."

    def handle(self, *args, **options):
        self.stdout.write(f"{retry_failed()} message(s) renvoyé(s)")
