"""A09 auto-close (RG09) and A16 licence expiry alerts (N05), daily at 02:00."""
from django.core.management.base import BaseCommand

from modules.helpdesk.services.inventory import expiring_licenses
from modules.helpdesk.services.tickets import auto_close


class Command(BaseCommand):
    help = "Close resolved tickets after the delay and announce expiring licences."

    def handle(self, *args, **options):
        self.stdout.write(f"{auto_close()} ticket(s) closed, {len(expiring_licenses())} licence alert(s)")
