from django.core.management.base import BaseCommand

from addons.contracts_billing import services as s
from addons.contracts_billing.models import Installment


class Command(BaseCommand):
    help = "Invoice the contract installments that are due (daily task)."

    def handle(self, *args, **o):
        n = sum(s.run(eid) for eid in Installment.objects.values_list("entity_id", flat=True).distinct())
        self.stdout.write(f"{n} échéance(s) facturée(s)")
