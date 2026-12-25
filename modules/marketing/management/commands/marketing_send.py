"""Scheduled task of module 24 (every 5 minutes): send the scheduled campaigns whose time has come."""

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Send the scheduled marketing campaigns that are due."

    def handle(self, *args, **opts):
        from modules.marketing import services as s

        self.stdout.write(f"sent: {s.send_due()}")
