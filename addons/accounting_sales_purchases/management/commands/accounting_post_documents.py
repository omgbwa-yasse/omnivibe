from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Retry the sales and purchases postings that failed (closed period, missing account, no journal)."

    def handle(self, *args, **opts):
        from addons.accounting_sales_purchases.services import retry_failed

        self.stdout.write(f"{retry_failed()} posting(s) done")
