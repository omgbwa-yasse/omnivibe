"""Demo data for the wave 7 add-ons (payroll and stock entries, purchase commitments, contract billing, dunning,
timesheets, recurring tasks, payslips by email). Idempotent: run it again, nothing is duplicated."""

import datetime as dt
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

ADDONS = [
    "accounting_payroll",
    "budgets_purchases",
    "contracts_billing",
    "subscriptions_dunning",
    "projects_timesheet_billing",
    "tasks_recurring",
    "payroll_payslip_email",
    "stock_valuation_accounting",
]
PARENTS = ["accounting", "payroll", "budgets", "purchases", "contracts", "subscriptions", "projects", "tasks", "stock"]


class Command(BaseCommand):
    help = "Fill the demo entity with data for the wave 7 add-ons."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=1)

    def handle(self, *args, entity, **opts):
        from omni.core.models import Entity

        ent = Entity.objects.get(pk=entity)
        root = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
        if ent.enabled_modules:
            ent.enabled_modules = sorted(set(ent.enabled_modules) | set(ADDONS) | set(PARENTS))
            ent.save(update_fields=["enabled_modules"])
        out = {}
        for step in (self.accounts, self.payroll, self.stock, self.contracts, self.timesheet, self.recurring):
            try:
                with transaction.atomic():
                    out[step.__name__] = step(ent, root)
            except (ValidationError, PermissionDenied, LookupError, ValueError) as e:
                out[step.__name__] = f"ignoré : {e}"
        for k, v in out.items():
            self.stdout.write(f"{k}: {v}")

    def accounts(self, ent, root):
        from modules.accounting import services as acc

        acc.install_defaults(entity_id=ent.pk)
        return "plan comptable complété"

    def payroll(self, ent, root):
        from addons.accounting_payroll import services as ap
        from modules.payroll.models import PayPeriod

        closed = PayPeriod.objects.filter(entity=ent, status="closed")
        states = [ap.post(p).state for p in closed]
        return f"{states.count('posted')} paie(s) passée(s), {states.count('blocked')} bloquée(s)"

    def stock(self, ent, root):
        from addons.stock_valuation_accounting.models import Posting
        from modules.products.models import Product
        from modules.stock import services as st

        if Posting.objects.filter(entity_id=ent.pk, move__reference="DEMO-W7").exists():
            return "déjà fait"
        p = Product.objects.filter(entity=ent).order_by("pk").first()
        if p is None:
            return "aucun produit"
        st.move(entity=ent, product=p, quantity=20, kind="receipt", unit_cost=Decimal("2500"), reference="DEMO-W7")
        st.move(entity=ent, product=p, quantity=6, kind="issue", reference="DEMO-W7")
        return f"2 mouvements de {p}"

    def contracts(self, ent, root):
        from addons.contracts_billing import services as cb
        from addons.subscriptions_dunning import services as sd

        return f"{cb.run(ent.pk)} échéance(s) facturée(s), relances : {sd.run(ent.pk)}"

    def timesheet(self, ent, root):
        from addons.projects_timesheet_billing import services as ts
        from addons.projects_timesheet_billing.models import TimeEntry
        from modules.contacts.models import Contact
        from modules.projects.models import Project

        pr = Project.objects.filter(entity=ent).exclude(status__in=["closed", "cancelled"]).order_by("pk").first()
        if pr is None:
            return "aucun projet"
        customer = Contact.objects.filter(entity=ent, kind="company").order_by("pk").first()
        ts.configure(actor=root, project=pr, customer=customer, hourly_rate=Decimal("15000"))
        if not TimeEntry.objects.filter(project=pr).exists():
            today = timezone.localdate()
            for days, h, note in ((3, "4", "Atelier de cadrage"), (2, "6.5", "Paramétrage"), (1, "3", "Formation")):
                ts.record(actor=root, project=pr, hours=Decimal(h), date=today - dt.timedelta(days=days), note=note)
        return f"temps saisis sur {pr}"

    def recurring(self, ent, root):
        from addons.tasks_recurring import services as tr
        from addons.tasks_recurring.models import Rule

        today = timezone.localdate()
        for title, freq in (("Relevé des compteurs", "weekly"), ("Clôture de caisse", "daily"),
                            ("Revue des impayés", "monthly")):
            if not Rule.objects.filter(entity=ent, title=title).exists():
                tr.save_rule(entity_id=ent.pk, actor=root, data={"title": title, "frequency": freq,
                                                                 "next_on": today.isoformat()})
        return f"{tr.run(ent.pk, actor=root)} tâche(s) créée(s)"
