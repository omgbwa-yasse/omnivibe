"""Demo data for the wave 3 add-ons (stock issues, restocking, automatic entries, salary transfers). Idempotent."""
import datetime as dt
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

ADDONS = ["sales_stock", "purchases_stock", "accounting_sales_purchases", "payroll_bank_transfer"]


class Command(BaseCommand):
    help = "Fill the demo entity with data for the wave 3 add-ons."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=1)

    def handle(self, *args, entity, **opts):
        from addons.accounting_sales_purchases import services as asp
        from addons.payroll_bank_transfer import services as pbt
        from addons.payroll_bank_transfer.models import TransferBatch
        from addons.sales_stock import services as ss
        from modules.accounting import services as acc
        from modules.hr.models import Employee
        from modules.payroll.models import PayPeriod, Payslip
        from modules.purchases.models import SupplierPrice
        from modules.sales.models import SalesDocument
        from modules.stock import services as stock
        from modules.stock.models import ReorderRule
        from omni.core.models import Entity

        ent = Entity.objects.get(pk=entity)
        root = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
        if ent.enabled_modules:
            ent.enabled_modules = sorted(set(ent.enabled_modules) | set(ADDONS))
            ent.save(update_fields=["enabled_modules"])
        acc.install_defaults(entity_id=ent.pk)

        docs = SalesDocument.objects.filter(entity=ent, kind="invoice",
                                            state__in=("posted", "paid")).order_by("-date")[:12]
        for d in docs:
            ss.issue(d)
            asp.post_sales(d)

        wh = stock.default_warehouse(ent)
        for sp in SupplierPrice.objects.filter(entity=ent, product__kind="product"):
            minimum = stock.available(sp.product, wh) + Decimal(20)
            ReorderRule.objects.get_or_create(entity=ent, product=sp.product, warehouse=wh,
                                              defaults={"minimum": minimum, "maximum": minimum * 3})

        start = dt.date(2026, 10, 1)
        per, _ = PayPeriod.objects.get_or_create(entity=ent, starts_on=start, defaults={
            "ends_on": dt.date(2026, 10, 31), "payment_date": dt.date(2026, 10, 28),
            "status": PayPeriod.Status.CLOSED})
        demo_pay = [("Afriland First Bank", "CM21 10005 00001 0458{:02d}7712 34", ""),
                    ("", "", "+237 677 {:02d}1 22 33"), ("SGC", "CM21 10003 00100 0712{:02d}3305 61", "")]
        for i, e in enumerate(Employee.objects.filter(entity=ent).order_by("pk")):
            if i < 5 and not (e.bank_account or e.mobile_money):  # the last one stays without details
                bank, account, momo = demo_pay[i % 3]
                e.bank_name, e.bank_account, e.mobile_money = bank, account.format(i), momo.format(i)
                e.save(update_fields=["bank_name", "bank_account", "mobile_money"])
            net = Decimal(180000 + 35000 * i)
            Payslip.objects.get_or_create(entity=ent, period=per, employee=e, defaults={
                "number": f"BP-2026-10-{i + 1:03d}", "gross": net * Decimal("1.2"), "deductions": net * Decimal("0.2"),
                "net": net, "employer_charges": net * Decimal("0.15")})
        if not TransferBatch.objects.filter(period=per, state="executed").exists():
            pbt.prepare(actor=root, period=per)
        self.stdout.write(f"{len(docs)} invoice(s), {ReorderRule.objects.filter(entity=ent).count()} rule(s), "
                          f"period {per.starts_on:%m/%Y} ready")
