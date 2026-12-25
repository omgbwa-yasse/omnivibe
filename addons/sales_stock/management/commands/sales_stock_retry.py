from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Retry the stock issues of posted invoices that failed (shortage at posting time)."

    def handle(self, *args, **opts):
        from addons.sales_stock.services import retry_failed

        self.stdout.write(f"{retry_failed()} invoice(s) issued")
