from django.core.management.base import BaseCommand

from modules.cloud_billing.services import dunning_run, renew_due


class Command(BaseCommand):
    help = "Nightly billing: renew due subscriptions (invoices), then reminders, suspension, cancellation."

    def handle(self, *args, **options):
        renewed = renew_due()
        d = dunning_run()
        self.stdout.write(f"{renewed} renewal(s); {d['reminded']} reminder(s), {d['suspended']} suspension(s), "
                          f"{d['cancelled']} cancellation(s).")
