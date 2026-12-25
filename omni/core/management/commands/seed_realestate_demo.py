"""Demo data of the real estate group v0.2 (48 Gestion locative; 100, 61, 62 to follow).

Runs after `seed_sector_demo`, which creates the v0.1 data (building, units, leases, rent calls). This
command adds what v0.2 brings, through each module's services and workflows. Idempotent: skipped when
the module already has its v0.2 data."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from omni.core.models import Entity

from .seed_education_demo import _contact

D = Decimal


class Command(BaseCommand):
    help = "Seed the v0.2 data of the real estate modules (entity 1 by default)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=1)

    def handle(self, *args, entity: int = 1, **opts):
        self.e = entity if isinstance(entity, Entity) else Entity.objects.get(pk=entity)
        self.u = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
        self.today = timezone.localdate()
        for name in ("property_rental",):
            if apps.is_installed(f"modules.{name}"):
                with transaction.atomic():
                    done = getattr(self, name)()
                self.stdout.write(f"{name}: {'ok' if done is not False else 'déjà fait'}")

    def c(self, name):
        return _contact(self.e, name)

    def d(self, days=0):
        return self.today + dt.timedelta(days=days)

    # ── 48 Gestion locative ───────────────────────────────────────────────────────────────
    def property_rental(self):
        from modules.property_rental import defaults
        from modules.property_rental import services as s
        from modules.property_rental.models import (
            ChargeExpense,
            ChargeType,
            Equipment,
            Guarantee,
            Incident,
            IndexSeries,
            IndexValue,
            Inspection,
            InspectionItem,
            Lease,
            ManagementMandate,
            Property,
            PropertyType,
            RentCall,
        )
        from modules.property_rental.workflows import incident_flow, lease_flow, statement_flow

        if ManagementMandate.objects.filter(entity=self.e).exists():
            return False
        defaults.install(self.e)
        bldg = Property.objects.filter(entity=self.e, units__isnull=False).distinct().first()
        if bldg is None:  # no v0.1 data: a small building of our own
            apt = PropertyType.objects.get(entity=self.e, code="apartment")
            bldg = Property.objects.create(
                entity=self.e,
                code="IMM-AKWA",
                name="Immeuble Akwa",
                type=PropertyType.objects.get(entity=self.e, code="building"),
                city="Douala",
            )
            for code, rent in (("1", "150000"), ("2", "150000")):
                Property.objects.create(
                    entity=self.e,
                    code=f"IMM-AKWA-{code}",
                    name=f"Appartement {code}",
                    type=apt,
                    parent=bldg,
                    surface=D("70"),
                    reference_rent=D(rent),
                    reference_charges=D("15000"),
                )
        owner = bldg.owner or self.c("SCI Les Palmiers")

        # Mandate and properties (RG12)
        m = ManagementMandate(
            entity=self.e,
            owner=owner,
            start_date=self.d(-400),
            fee_rate=D("8"),
            payout_day=10,
            bank_account="CM21 10005 00001 0123456789 12",
            created_by=self.u,
        )
        s.validate_mandate(m)
        m.save()
        for p in Property.objects.filter(pk=bldg.pk) | bldg.units.all():
            p.mandate = m
            s.validate_property(p)
            p.save()
        units = list(bldg.units.order_by("code"))

        # Equipment (RG15) and index values (RG06)
        Equipment.objects.create(
            entity=self.e,
            property=units[0],
            name="Chauffe-eau 100 L",
            brand="Ariston",
            installed_on=self.d(-200),
            warranty_until=self.d(530),
        )
        Equipment.objects.create(
            entity=self.e, property=units[0], name="Climatiseur séjour", brand="LG", installed_on=self.d(-900)
        )
        series = IndexSeries.objects.get(entity=self.e, code="national")
        for year, value in ((self.today.year - 1, "100"), (self.today.year, "103.2")):
            IndexValue.objects.get_or_create(
                entity=self.e, series=series, period=dt.date(year, 1, 1), defaults={"value": D(value)}
            )

        # Leases of the v0.1 demo: check-in inspection by element, then activation (RG09)
        rooms = (("Séjour", "Murs"), ("Séjour", "Sol"), ("Cuisine", "Évier"), ("Chambre 1", "Fenêtre"))
        for lease in Lease.objects.filter(entity=self.e, status="draft", property__parent=bldg).order_by("number"):
            insp, _c = Inspection.objects.get_or_create(
                entity=self.e, lease=lease, kind="entry", defaults={"date": lease.start_date, "keys": 2}
            )
            for room, element in rooms:
                InspectionItem.objects.get_or_create(
                    entity=self.e, inspection=insp, room=room, element=element, defaults={"state": "good"}
                )
            s.sign_inspection(insp, self.u, {})
            lease_flow.run(lease, "activate", actor=self.u)
        leases = list(Lease.objects.filter(entity=self.e, status="active", property__parent=bldg).order_by("number"))
        if leases:
            Guarantee.objects.create(
                entity=self.e,
                lease=leases[0],
                kind="person",
                guarantor=self.c("Paul Mbarga"),
                amount=leases[0].rent * 12,
                valid_until=self.d(700),
            )

        # Payments of the month, matched to the calls (RG05); the third tenant stays late (RG10)
        for i, lease in enumerate(leases):
            if i == 2:
                continue
            due = sum((c.balance for c in lease.rent_calls.filter(status__in=["due", "partial"])), D("0"))
            if due:
                s.receive_payment(
                    lease, self.u, {"amount": str(due), "method": "mobile" if i % 2 else "transfer", "date": self.today}
                )
        s.send_reminders(entity_id=self.e.pk, on=self.today, actor=self.u)

        # Charges of last year and the settlement of the first lease (RG11)
        last = self.today.year - 1
        for code, amount, label in (
            ("water", "1200000", "Eau — compteur général"),
            ("caretaker", "2400000", "Gardiennage 12 mois"),
            ("cleaning", "600000", "Nettoyage des parties communes"),
            ("property_tax", "900000", "Impôt foncier"),
        ):
            ChargeExpense.objects.create(
                entity=self.e,
                property=bldg,
                type=ChargeType.objects.get(entity=self.e, code=code),
                date=dt.date(last, 6, 30),
                amount=D(amount),
                label=label,
            )
        if leases and leases[0].start_date.year <= last:
            s.settle_charges(leases[0], self.u, {"year": last})

        # Owner works closed this month (RG15) and the owner statement (RG13)
        for inc in Incident.objects.filter(entity=self.e, property__parent=bldg, status__in=["open", "in_progress"]):
            if inc.charged_to == "owner":
                incident_flow.run(inc, "close", actor=self.u, data={"on": self.today.isoformat()})
        st = s.build_statement(m, self.u, {"month": self.today.isoformat()})
        if st.lines.exists():
            statement_flow.run(st, "validate", actor=self.u)

        # An ended lease on the free unit: comparison, motivated deduction, deposit still to refund (RG08)
        free = next((u for u in units if u.status == "available"), None)
        if free:
            lease = Lease(
                entity=self.e,
                property=free,
                tenant=self.c("Lucie Tchami"),
                start_date=self.d(-420),
                rent=free.reference_rent or D("90000"),
                charges=free.reference_charges,
                deposit=(free.reference_rent or D("90000")) * 2,
                currency="XAF",
                created_by=self.u,
            )
            s.validate_lease(lease)
            from omni.vertical import assign_number

            assign_number(
                lease, module="property_rental", setting="numbering.lease_pattern", name="lease", on=lease.start_date
            )
            lease.save()
            entry = Inspection.objects.create(
                entity=self.e, lease=lease, kind="entry", date=lease.start_date, signed_by_tenant=True, keys=2
            )
            for room, element in rooms:
                InspectionItem.objects.create(entity=self.e, inspection=entry, room=room, element=element)
            lease = lease_flow.run(lease, "activate", actor=self.u)
            lease = lease_flow.run(
                lease, "give_notice", actor=self.u, data={"reason": "Mutation professionnelle", "on": self.d(-100)}
            )
            exit_ = Inspection.objects.create(entity=self.e, lease=lease, kind="exit", date=self.d(-8), keys=2)
            s.copy_entry_items(exit_, self.u, {})
            exit_.items.filter(element="Murs").update(state="poor", notes="Trous de fixation, peinture tachée")
            item = exit_.items.get(element="Murs")
            s.deduct_degradations(lease, self.u, {"amounts": {str(item.pk): "45000"}})
            lease_flow.run(lease, "end", actor=self.u, data={"offset_arrears": False})
        RentCall.objects.filter(entity=self.e, kind="rent", lease__status="ended", status="due").update(
            status="cancelled", status_reason="Bail de démonstration terminé"
        )
        return True
