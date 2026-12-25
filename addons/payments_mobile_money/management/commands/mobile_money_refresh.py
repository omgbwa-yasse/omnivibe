from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Read back the operator's answer for the mobile money payments still waiting; expire old links."

    def handle(self, *args, **options):
        from addons.payments_mobile_money.services import refresh_pending
        self.stdout.write(f"{refresh_pending()} payment(s) settled.")
