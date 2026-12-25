"""Demo of the collection agent: five members followed by the admin, savings, two loans disbursed, the
admin's cash day open. Idempotent: run it again and nothing is duplicated."""
from __future__ import annotations

from decimal import Decimal as D

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from modules.contacts.models.contact import Contact
from modules.microfinance import defaults
from modules.microfinance import services as s
from modules.microfinance.models import (
    Branch,
    CashDesk,
    CashSession,
    CreditAnalysis,
    Guarantee,
    GuaranteeType,
    Loan,
    LoanProduct,
    Member,
    SavingsAccount,
    SavingsProduct,
)
from modules.microfinance.workflows import loan_flow, member_flow
from omni.core.models import Entity

PEOPLE = [("Awa Ngono", "+237 699 10 20 30", 85000, "500000"), ("Paul Etoundi", "+237 677 45 12 09", 42000, None),
          ("Mireille Abena", "+237 695 33 21 70", 120500, "300000"), ("Samuel Nkodo", "+237 650 11 98 44", 15000, None),
          ("Chantal Mvondo", "+237 699 87 65 43", 60000, None)]


class Command(BaseCommand):
    help = "Données de démonstration de l'application agent de collecte."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=1)

    @transaction.atomic
    def handle(self, *args, entity, **opts):
        e = Entity.objects.get(pk=entity)
        User = get_user_model()
        admin = User.objects.filter(is_superuser=True).order_by("pk").first()
        committee, _ = User.objects.get_or_create(username="comite.credit.demo",
                                                  defaults={"first_name": "Comité", "last_name": "de crédit",
                                                            "is_superuser": True})
        if committee.has_usable_password():
            committee.set_unusable_password()
            committee.save()
        try:
            from country_packs.compliance_finance.services import install_defaults
            install_defaults(e)
        except Exception:  # noqa: BLE001 — the scale is optional for the demo
            pass
        defaults.install(e)
        branch = Branch.objects.filter(entity=e).first()
        desk, _ = CashDesk.objects.get_or_create(entity=e, code="terrain", defaults={"name": "Collecte terrain",
                                                                                   "branch": branch})
        today = timezone.localdate()
        if not CashSession.objects.filter(entity=e, teller=admin, status="open").exists():
            CashSession.objects.create(entity=e, desk=desk, teller=admin, date=today, opening_cash=D("200000"))
        try:
            from country_packs.compliance_aml.models import CustomerDueDiligence
        except ImportError:
            CustomerDueDiligence = None
        demand = SavingsProduct.objects.get(entity=e, code="demand")
        made = 0
        for name, phone, saved, credit in PEOPLE:
            c, _ = Contact.objects.get_or_create(entity=e, name=name, defaults={"kind": "person", "phone": phone})
            m = Member.objects.filter(entity=e, contact=c).first()
            if m is None:
                if CustomerDueDiligence is not None:
                    CustomerDueDiligence.objects.get_or_create(entity=e, contact=c, defaults={"level": "enhanced"})
                m = Member(entity=e, contact=c, joined_on=today, monthly_income=D("600000"), kind="individual",
                           branch=branch, gender="f", officer=admin)
                s.validate_member(m)
                m.save()
                s.subscribe_shares(m, admin, {"count": 2})
                m = member_flow.run(m, "admit", actor=admin)
                made += 1
            acc = SavingsAccount.objects.filter(member=m, product=demand).first()
            if acc is None:
                acc = SavingsAccount(entity=e, member=m, product=demand, opened_on=today)
                s.validate_savings(acc)
                acc.save()
                s.post_savings(acc, kind="deposit", amount=saved, actor=admin, reference="Ouverture")
            if credit and not Loan.objects.filter(member=m).exists():
                o = Loan(entity=e, member=m, product=LoanProduct.objects.get(entity=e, code="trade"), amount=D(credit),
                         term_months=6, created_by=admin, officer=admin)
                s.validate_loan(o)
                o.number = f"CR-DEMO-{Loan.objects.filter(entity=e).count() + 1}"
                o.save()
                a = CreditAnalysis(entity=e, loan=o, business_revenue=D("900000"), business_expenses=D("300000"))
                s.validate_analysis(a)
                a.save()
                g = Guarantee(entity=e, loan=o, type=GuaranteeType.objects.get(entity=e, code="deposit"),
                              description="Dépôt de garantie", value=D(credit))
                s.validate_guarantee(g)
                g.save()
                o = loan_flow.run(o, "submit", actor=admin)
                o = loan_flow.run(o, "approve", actor=committee)
                loan_flow.run(o, "disburse", actor=admin, data={"date": today.isoformat(),
                                                                "savings_account_id": acc.pk})
        self.stdout.write(f"Collecte : {made} membre(s) créé(s) pour {e.name}.")
