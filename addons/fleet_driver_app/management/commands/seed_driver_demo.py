"""Demo of the driver app: the admin drives a van today, three deliveries to make. Idempotent."""
from __future__ import annotations

import datetime as dt

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from modules.fleet.models import DocumentType, Driver, Round, Vehicle
from modules.fleet.services import deliveries as dlv
from modules.fleet.services import rounds as rnd
from modules.fleet.services import vehicles as veh

PAPERS = ("insurance", "inspection", "registration", "road_tax")

STOPS = [("Boutique Ndoumbè", "Rue Joss, Akwa, Douala", "+237 699 00 00 01", "08:00–10:00"),
         ("Pharmacie du Wouri", "Bd de la Liberté, Douala", "+237 677 00 00 02", "10:00–12:00"),
         ("Quincaillerie Bonabéri", "Carrefour Bonabéri, Douala", "+237 695 00 00 03", "14:00–16:00")]


class Command(BaseCommand):
    help = "Données de démonstration de l'application chauffeur hors ligne."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=1)

    @transaction.atomic
    def handle(self, *args, entity, **opts):
        admin = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
        today = timezone.localdate()
        # the admin is not on the entity's staff list: the demo driver record is written directly
        drv, _ = Driver.objects.get_or_create(entity_id=entity, user=admin, defaults={
            "licence_number": "CM-DEMO-001", "licence_categories": ["B", "C"],
            "licence_expires_on": today + dt.timedelta(days=700), "phone": "+237 699 99 99 99"})
        if Round.objects.filter(entity_id=entity, driver=drv, date=today).exclude(status="cancelled").exists():
            self.stdout.write("Tournée du jour déjà prête.")
            return
        v = Vehicle.objects.filter(entity_id=entity, status="available").order_by("plate").first()
        for dt_ in DocumentType.objects.filter(entity_id=entity, code__in=PAPERS):
            if not v.documents.filter(type=dt_, expires_on__gte=today).exists():
                veh.add_document(actor=admin, vehicle=v, type_id=dt_.pk, issued_on=today - dt.timedelta(days=30),
                                 expires_on=today + dt.timedelta(days=300))
        r = rnd.create_round(actor=admin, entity_id=entity, date=today, vehicle_id=v.pk, driver_id=drv.pk,
                             notes="Tournée de démonstration")
        ids = [dlv.create_delivery(actor=admin, entity_id=entity, planned_on=today, recipient_name=n, address=a,
                                   recipient_phone=p, window=w, packages=2).pk for n, a, p, w in STOPS]
        rnd.add_deliveries(actor=admin, round_=r, delivery_ids=ids, notify=False)
        self.stdout.write(f"Tournée {r.number} prête ({v.plate}, {len(ids)} livraisons).")
