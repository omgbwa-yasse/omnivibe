"""Demo data of module 67: CIMA branches (defaults) and a few insurers of Cameroon, for every entity (idempotent)."""
import datetime as dt
from decimal import Decimal as D

from django.core.management.base import BaseCommand

from modules.contacts.models.contact import Contact
from omni.core.models import Entity

from ...defaults import install
from ...models import Branch, CommissionRate, Insurer, Policy
from ...services import price

INSURERS = [
    ("AXA", "AXA Assurances Cameroun", "Douala"),
    ("ACTIVA", "Activa Assurances", "Douala"),
    ("CHANAS", "Chanas Assurances", "Douala"),
    ("SAAR", "Saham / Sanlam Assurance Cameroun", "Douala"),
    ("AREA", "Area Assurances", "Yaoundé"),
    ("ZENITHE", "Zenithe Insurance", "Douala"),
]


CLIENTS = [
    ("company", "Brasseries du Littoral SA", "Douala"),
    ("company", "Transports Ngoa & Fils", "Yaoundé"),
    ("company", "Clinique La Providence", "Bafoussam"),
    ("person", "Jean-Paul Essomba", "Yaoundé"),
    ("person", "Aïcha Bello", "Garoua"),
    ("person", "Marie-Claire Nkoulou", "Douala"),
]

# (insurer number, client, insurer, branch, risk, sum insured, net premium, fees)
POLICIES = [
    ("AXA-AU-2026-0412", 1, "AXA", "motor", "Flotte de 4 camions Mercedes Actros (LT 2345 A à LT 2348 A)",
     "180000000", "4200000", "25000"),
    ("ACT-IN-2026-1187", 0, "ACTIVA", "fire", "Usine et entrepôt de Bonabéri : bâtiments et stocks",
     "2500000000", "9800000", "50000"),
    ("CHA-SA-2026-0093", 2, "CHANAS", "health", "Couverture santé du personnel (38 salariés et ayants droit)",
     "0", "11400000", "40000"),
    ("AREA-AU-2026-2210", 3, "AREA", "motor", "Toyota RAV4 immatriculé CE 812 KL",
     "22000000", "385000", "10000"),
    ("SAAR-VI-2026-0557", 4, "SAAR", "life", "Contrat épargne retraite, versements trimestriels",
     "15000000", "600000", "5000"),
    ("ZEN-RC-2026-0034", 5, "ZENITHE", "liability", "Responsabilité civile chef de famille",
     "50000000", "75000", "5000"),
]

# Usual brokerage rates (% of net premium): first year, renewals.
RATES = {"motor": ("12", "10"), "fire": ("15", "12.5"), "liability": ("15", "12.5"), "health": ("10", "8"),
         "transport": ("15", "12.5"), "life": ("5", "2")}


class Command(BaseCommand):
    help = "Seed demo branches and insurers of the insurance brokerage module."

    def handle(self, *args, **options):
        for entity in Entity.objects.all():
            n = install(entity)
            created = 0
            for code, name, city in INSURERS:
                if Insurer.objects.filter(entity=entity, code=code).exists():
                    continue
                contact = Contact.objects.filter(entity=entity, name=name).first() or Contact.objects.create(
                    entity=entity, kind=Contact.Kind.COMPANY, name=name, city=city, country="CM")
                Insurer.objects.create(entity=entity, contact=contact, code=code, remittance_days=30)
                created += 1
            clients = []
            for kind, name, city in CLIENTS:
                clients.append(Contact.objects.filter(entity=entity, name=name).first() or Contact.objects.create(
                    entity=entity, kind=kind, name=name, city=city, country="CM"))
            insurers = {i.code: i for i in Insurer.objects.filter(entity=entity)}
            branches = {b.code: b for b in Branch.objects.filter(entity=entity)}
            rates = 0
            for ins in insurers.values():
                for bc, (r, rr) in RATES.items():
                    if bc in branches and not CommissionRate.objects.filter(insurer=ins, branch=branches[bc]).exists():
                        CommissionRate.objects.create(entity=entity, insurer=ins, branch=branches[bc],
                                                      rate=D(r), renewal_rate=D(rr))
                        rates += 1
            for p in Policy.objects.filter(entity=entity, status="draft", insurer_number__in=[x[0] for x in POLICIES]):
                price(p)
                p.save()
            policies = 0
            start = dt.date(2026, 1, 1)
            for num, ci, ic, bc, risk, si, net, fees in POLICIES:
                if ic not in insurers or bc not in branches:
                    continue
                if Policy.objects.filter(entity=entity, insurer_number=num).exists():
                    continue
                p = Policy(entity=entity, insurer_number=num, client=clients[ci], insurer=insurers[ic],
                           branch=branches[bc], risk=risk, sum_insured=D(si), net_premium=D(net), fees=D(fees),
                           start=start, end=dt.date(2026, 12, 31))
                try:
                    price(p)
                except Exception:  # no commission agreement: keep the premium without the computed parts
                    pass
                p.save()
                policies += 1
            self.stdout.write(f"{entity}: {n} defaults, {created} insurers, {rates} rates, {policies} policies")
