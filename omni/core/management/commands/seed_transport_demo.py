"""Demo data of the transport and logistics modules (49 Garage, 63 Location de véhicules, 64 Transport de
voyageurs, 65 Transit, 92 Entrepôt pour tiers, 93 Coursier).

Idempotent: a module that already has data in the entity is skipped. Records go through each module's
services and workflows, so numbering, rules and states are the real ones."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import models, transaction
from django.utils import timezone

from omni.core.models import Entity

from .seed_culture_agri_demo import Command as Base
from .seed_education_demo import _contact

D = Decimal


class Command(Base):
    help = "Seed garage, vehicle rental, passenger transport, freight, warehousing and courier (entity 1)."

    def handle(self, *args, entity: int = 1, **opts):
        self.e = Entity.objects.get(pk=entity)
        self.u = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
        self.today = timezone.localdate()
        self.now = timezone.now().replace(microsecond=0)
        for name in ("garage", "vehicle_rental", "passenger_transport", "freight_forwarding", "warehousing",
                     "courier"):
            if apps.is_installed(f"modules.{name}"):
                with transaction.atomic():
                    getattr(self, name)()
                self.stdout.write(f"{name}: ok")

    def mk(self, _module, _cls, **kw):
        """Same as the base helper, with names that cannot clash with a field called `model`."""
        from omni.vertical import assign_number

        res = self._res(_module, _cls)
        o = _cls(entity=self.e, created_by=self.u, **kw)
        if res.validate:
            res.validate(o)
        if res.numbering:
            df = res.numbering.get("date_field")
            assign_number(o, module=_module, setting=res.numbering["setting"], name=res.numbering["name"],
                          on=getattr(o, df) if df else None, number_field=res.numbering.get("field", "number"))
        o.save()
        return o

    def _product(self, code, name, price, cost, qty):
        from modules.products.models import Product, UnitOfMeasure
        from modules.stock import services as stock

        p = Product.objects.filter(entity=self.e, code=code).first()
        if p is None:
            unit, _c = UnitOfMeasure.objects.get_or_create(entity=self.e, code="u",
                                                           defaults={"labels": {"fr": "Unité"}})
            p = Product.objects.create(entity=self.e, code=code, name=name, unit=unit, kind="product",
                                       sale_price=D(price), purchase_price=D(cost), currency="XAF")
            if qty:
                stock.move(entity=self.e, product=p, quantity=qty, kind="receipt")
        return p

    # ── 49 Garage ─────────────────────────────────────────────────────────────────────────
    def garage(self):
        """49 v0.2: bookings, check-in, quotes, catalogue jobs and clocking, parts, sublet, quality control,
        delivery with warranties, courtesy car, reminders and a recall. Tops up a v0.1 demo (vehicles kept)."""
        from django.contrib.auth import get_user_model

        from modules.garage import services as s
        from modules.garage.models import (
            Bay,
            Booking,
            CourtesyLoan,
            CourtesyVehicle,
            Job,
            Operation,
            PartRequest,
            RecallCampaign,
            RepairLine,
            ServicePlan,
            Sublet,
            Vehicle,
        )
        from modules.garage.workflows import booking_flow, order_flow

        if self.skip("garage", Job):
            return
        self.defaults("garage")
        mech, _c = get_user_model().objects.get_or_create(username="mecanicien.demo", defaults={
            "first_name": "Rodrigue", "last_name": "Nkou"})
        self._product("GAR-HUILE", "Huile moteur 5W30 (5 L)", "22000", "15000", 40)
        self._product("GAR-FILTRE", "Filtre à huile", "8000", "5000", 30)
        pads = self._product("GAR-PLAQ", "Plaquettes de frein avant", "35000", "24000", 12)
        self._product("GAR-COURROIE", "Kit de distribution", "95000", "68000", 0)
        Operation.objects.filter(entity=self.e, code="vidange").update(
            parts=[{"product_code": "GAR-HUILE", "quantity": 1}, {"product_code": "GAR-FILTRE", "quantity": 1}])
        Operation.objects.filter(entity=self.e, code="distribution").update(
            parts=[{"product_code": "GAR-COURROIE", "quantity": 1}])
        ops = {o.code: o for o in Operation.objects.filter(entity=self.e)}
        bays = {b.code: b for b in Bay.objects.filter(entity=self.e)}
        plan = ServicePlan.objects.get(entity=self.e, code="standard")
        cars = [("Jean Mbarga", "LT-482-AB", "Toyota", "Corolla", 2018, "JTDBR32E720123456"),
                ("Awa Bello", "CE-117-BK", "Hyundai", "Tucson", 2021, ""),
                ("Transports Ndjock", "LT-903-HJ", "Mitsubishi", "L200", 2016, ""),
                ("Pauline Ewane", "CE-655-KL", "Suzuki", "Swift", 2022, ""),
                ("Hervé Tchinda", "LT-210-GT", "Toyota", "Corolla", 2017, "JTDBR32E720777001")]
        v = {}
        for who, plate, make, model, year, vin in cars:
            car = Vehicle.objects.filter(entity=self.e, plate=plate).first() or self.mk(
                "garage", Vehicle, customer=_contact(self.e, who), plate=plate, make=make, model=model)
            Vehicle.objects.filter(pk=car.pk).update(year=year, vin=vin, service_plan=plan)
            v[plate] = Vehicle.objects.get(pk=car.pk)

        def run(o, *steps, **data):
            for step in steps:
                o = order_flow.run(o, step, actor=self.u, data=data)
            return o

        def jobs(o, *codes):
            out = []
            for code in codes:
                j = Job(entity=self.e, order=o, operation=ops[code], technician=mech, bay=o.bay, created_by=self.u)
                s.validate_job(j)
                j.save()
                out.append(j)
            return out

        def clocked(j):
            s.clock_in(j, self.u, {"technician_id": mech.pk})
            s.clock_out(j, self.u, {"finished": True})

        # 1. Delivered: full cycle with quote, parts, quality control, warranties
        o = s.new_order(vehicle=v["LT-482-AB"], complaint="Révision des 95 000 km", mileage=95000, actor=self.u,
                        bay=bays["pont1"])
        s.checkin(o, self.u, {"fuel_eighths": 3, "damages": "Rayure portière arrière gauche",
                              "signed_by": "Jean Mbarga"})
        (vid,) = jobs(o, "vidange")
        s.add_catalogue_parts(vid, self.u, {})
        (rev,) = jobs(o, "revision")
        o = run(o, "quote")
        o = run(o, "approve", accepted_by="Jean Mbarga")
        o = run(o, "start")
        clocked(vid)
        clocked(rev)
        o = run(o, "finish")
        s.quality_check(o, self.u, {"passed": True, "road_test_km": 4})
        run(o, "deliver")
        # 2. In the workshop, waiting for a timing belt kit, with a courtesy car out
        o = s.new_order(vehicle=v["LT-903-HJ"], complaint="Bruit moteur, distribution à faire", mileage=152400,
                        actor=self.u, bay=bays["pont2"])
        s.checkin(o, self.u, {"fuel_eighths": 2, "signed_by": "M. Ndjock"})
        (dist,) = jobs(o, "distribution")
        s.add_catalogue_parts(dist, self.u, {})
        o = run(o, "quote")
        o = run(o, "approve", accepted_by="M. Ndjock")
        o = run(o, "start")
        s.clock_in(dist, self.u, {"technician_id": mech.pk})
        s.clock_out(dist, self.u, {})
        PartRequest.objects.filter(order=o).update(supplier=_contact(self.e, "CFAO Motors Pièces"),
                                                   expected_on=self.today + dt.timedelta(days=2))
        run(o, "wait_parts")
        cv = CourtesyVehicle.objects.get_or_create(entity=self.e, code="pret1", defaults={
            "name": "Kia Picanto de prêt", "plate": "LT-900-CV", "make": "Kia"})[0]
        loan = CourtesyLoan(entity=self.e, order=o, vehicle=cv, driver_licence="CE-2009-44120",
                            out_at=timezone.now() - dt.timedelta(days=1), mileage_out=0, fuel_out=8, created_by=self.u)
        s.validate_loan(loan)
        loan.save()
        # 3. Quote sent, waiting for the customer (brakes + air conditioning, sublet)
        o = s.new_order(vehicle=v["CE-117-BK"], complaint="Freins qui grincent, climatisation faible",
                        mileage=43800, actor=self.u)
        jobs(o, "freins_av", "clim")
        line = RepairLine(entity=self.e, order=o, kind="part", product=pads, description=pads.name, quantity=D(1))
        s.validate_line(line)
        line.save()
        Sublet.objects.create(entity=self.e, order=o, supplier=_contact(self.e, "Froid Auto Akwa"),
                              description="Recherche de fuite du circuit de climatisation", cost=D("25000"),
                              created_by=self.u)
        run(o, "quote")
        # 4. Done, waiting for quality control
        o = s.new_order(vehicle=v["CE-655-KL"], complaint="Vidange", mileage=24500, actor=self.u, bay=bays["fosse"])
        (j,) = jobs(o, "vidange")
        o = run(o, "start")
        clocked(j)
        run(o, "finish")
        # Bookings, reminders, recall
        for plate, days, hour, bay, req in (("LT-210-GT", 1, 8, "pont1", "Révision et contrôle des freins"),
                                            ("CE-655-KL", 1, 14, "diag", "Voyant airbag"),
                                            ("LT-482-AB", 3, 9, "pont2", "Parallélisme")):
            b = Booking(entity=self.e, vehicle=v[plate], bay=bays[bay], request=req, hours=D("2"),
                        start=timezone.make_aware(dt.datetime.combine(self.today + dt.timedelta(days=days),
                                                                      dt.time(hour))), created_by=self.u)
            s.validate_booking(b)
            b.save()
        b = Booking.objects.create(entity=self.e, vehicle=v["CE-117-BK"], bay=bays["pont2"], request="Pneus",
                                   start=timezone.now() - dt.timedelta(days=2), created_by=self.u)
        booking_flow.run(b, "no_show", actor=self.u)
        Vehicle.objects.filter(pk=v["LT-210-GT"].pk).update(next_service_date=self.today + dt.timedelta(days=5),
                                                            mileage=61000)
        s.due_reminders(entity_id=self.e.pk)
        rc = RecallCampaign.objects.get_or_create(entity=self.e, code="toy-airbag-2026", defaults={
            "name": "Airbag passager (rappel Toyota)", "make": "Toyota", "model": "Corolla", "year_from": 2015,
            "year_to": 2019, "vin_prefix": "JTD", "operation": ops["diag"], "reference": "TC-2026-114",
            "ends_on": self.today + dt.timedelta(days=180)})[0]
        s.scan_recalls(rc)

    # ── 63 Location de véhicules ──────────────────────────────────────────────────────────
    def vehicle_rental(self):
        """63 v0.2: branches, season, fleet with documents, drivers, rentals in every state, damage within the
        excess, deposits, a fine, a transfer, a downtime sent to the garage, an incident. Tops up a v0.1 demo."""
        from modules.vehicle_rental import services as s
        from modules.vehicle_rental.models import (
            Agreement,
            Branch,
            BranchRoute,
            Category,
            Driver,
            Extra,
            FleetVehicle,
            Incident,
            Inspection,
            Reservation,
            Season,
            TrafficFine,
            Transfer,
            VehicleDocument,
        )
        from modules.vehicle_rental.workflows import (
            agreement_flow,
            fine_flow,
            fleet_flow,
            reservation_flow,
            transfer_flow,
        )

        if self.skip("vehicle_rental", Branch):
            return
        self.defaults("vehicle_rental")
        cats = {c.code: c for c in Category.objects.filter(entity=self.e)}
        dla = Branch.objects.get_or_create(entity=self.e, code="dla", defaults={
            "name": "Douala Akwa", "address": "Boulevard de la Liberté", "opening_hours": "7 h – 20 h"})[0]
        yde = Branch.objects.get_or_create(entity=self.e, code="yde", defaults={
            "name": "Yaoundé centre", "address": "Avenue Kennedy", "opening_hours": "8 h – 19 h"})[0]
        BranchRoute.objects.get_or_create(entity=self.e, origin=dla, destination=yde, defaults={"fee": D("35000")})
        BranchRoute.objects.get_or_create(entity=self.e, origin=yde, destination=dla, defaults={"fee": D("35000")})
        Season.objects.get_or_create(entity=self.e, code="fetes", defaults={
            "name": "Fêtes de fin d'année", "starts_on": dt.date(self.today.year, 12, 20),
            "ends_on": dt.date(self.today.year + 1, 1, 5), "multiplier": D("115")})
        fleet = [("LT-101-LV", "eco", "Kia", "Picanto", dla), ("LT-102-LV", "eco", "Toyota", "Yaris", dla),
                 ("LT-103-LV", "eco", "Hyundai", "i10", yde), ("LT-104-LV", "eco", "Suzuki", "Dzire", dla),
                 ("LT-201-LV", "suv", "Toyota", "Fortuner", dla), ("LT-202-LV", "suv", "Mitsubishi", "Pajero", yde),
                 ("LT-301-LV", "van", "Toyota", "Hiace", dla)]
        cars = {}
        for i, (plate, cat, make, model, branch) in enumerate(fleet):
            car = FleetVehicle.objects.filter(entity=self.e, plate=plate).first() or self.mk(
                "vehicle_rental", FleetVehicle, plate=plate, category=cats[cat], make=make, model=model)
            FleetVehicle.objects.filter(pk=car.pk).update(branch=branch, year=2022 + i % 3,
                                                          next_service_km=20000 + i * 10000)
            if car.mileage == 0:
                FleetVehicle.objects.filter(pk=car.pk).update(mileage=12000 + i * 7000)
            for kind, days in (("insurance", 200), ("inspection", 150)):
                VehicleDocument.objects.get_or_create(entity=self.e, vehicle=car, kind=kind, defaults={
                    "reference": f"{kind[:3].upper()}-{plate}", "issuer": "Activa Assurances" if kind == "insurance"
                    else "Centre de contrôle Bonabéri", "valid_until": self.today + dt.timedelta(days=days)})
            cars[plate] = FleetVehicle.objects.get(pk=car.pk)
        people = [("Awa Bello", "1990-05-01", "CM-DL-55871", "2012-03-01"),
                  ("Hervé Tchinda", "1985-11-12", "CM-DL-40233", "2006-07-15"),
                  ("Marie Ngo Bassa", "1993-02-20", "CM-DL-61902", "2015-09-10"),
                  ("Samuel Eto Mbia", "1988-08-08", "CM-DL-38110", "2009-01-20")]
        drivers = {}
        for name, birth, lic, issued in people:
            drivers[name] = Driver.objects.filter(entity=self.e, licence_number=lic).first() or Driver.objects.create(
                entity=self.e, contact=_contact(self.e, name), full_name=name, birth_date=dt.date.fromisoformat(birth),
                licence_number=lic, licence_issued=dt.date.fromisoformat(issued), licence_expires=dt.date(2034, 12, 31),
                phone="6 77 00 00 00", created_by=self.u)
        Driver.objects.filter(pk=drivers["Samuel Eto Mbia"].pk).update(
            blacklisted=True, blacklist_reason="Véhicule rendu endommagé sans déclaration (2025)")
        extras = {x.code: x for x in Extra.objects.filter(entity=self.e)}

        def agreement(car, who, start, days, **kw):
            a = Agreement(entity=self.e, customer=_contact(self.e, who), vehicle=car, driver=drivers[who],
                          planned_start=start, planned_end=start + dt.timedelta(days=days), created_by=self.u, **kw)
            s.validate_agreement(a)
            from omni.vertical import assign_number
            assign_number(a, module="vehicle_rental", setting="numbering.agreement_pattern", name="agreement")
            a.save()
            return a

        def depart(a, km, options=()):
            from modules.vehicle_rental.models import RentalExtra
            for code in options:
                x = extras[code]
                RentalExtra.objects.create(entity=self.e, agreement=a, extra=x, unit_price=x.price,
                                           created_by=self.u)
            Inspection.objects.create(entity=self.e, agreement=a, kind="out", km=km, fuel_eighths=8,
                                      signed_by_customer=True, created_by=self.u)
            return agreement_flow.run(a, "open", actor=self.u, data={"deposit_method": "card",
                                                                     "deposit_reference": f"PRE-{a.pk:05d}"})

        # Returned 10 days ago, with a damage within the partial excess buy-back and an extra fuel charge
        car = cars["LT-201-LV"]
        a = depart(agreement(car, "Awa Bello", self.now - dt.timedelta(days=15), 4, branch_out=dla, branch_in=dla),
                   car.mileage, ("cdw", "gps"))
        Agreement.objects.filter(pk=a.pk).update(out_at=self.now - dt.timedelta(days=15))
        a.refresh_from_db()
        Inspection.objects.create(entity=self.e, agreement=a, kind="in", km=car.mileage + 1150, fuel_eighths=5,
                                  damages=[{"zone": "pare-chocs arrière", "description": "Rayure profonde",
                                            "new": True, "cost": 140000}], signed_by_customer=True, created_by=self.u)
        a = agreement_flow.run(a, "return", actor=self.u,
                               data={"in_at": (self.now - dt.timedelta(days=11)).isoformat()})
        fine = TrafficFine(entity=self.e, vehicle=car, offence_at=self.now - dt.timedelta(days=13, hours=4),
                           reference="AV-2026-118734", authority="Police routière Douala", offence="Excès de vitesse",
                           amount=D("25000"), created_by=self.u)
        s.validate_fine(fine)
        fine.save()
        fine_flow.run(fine, "recharge", actor=self.u)
        # One-way rental Douala → Yaoundé, returned yesterday: deposit to release in a few days
        car = cars["LT-102-LV"]
        a = depart(agreement(car, "Marie Ngo Bassa", self.now - dt.timedelta(days=4), 3, branch_out=dla,
                             branch_in=yde), car.mileage, ("child_seat",))
        Agreement.objects.filter(pk=a.pk).update(out_at=self.now - dt.timedelta(days=4))
        a.refresh_from_db()
        Inspection.objects.create(entity=self.e, agreement=a, kind="in", km=car.mileage + 290, fuel_eighths=8,
                                  signed_by_customer=True, created_by=self.u)
        agreement_flow.run(a, "return", actor=self.u, data={"in_at": (self.now - dt.timedelta(days=1)).isoformat()})
        # Out now: one overdue since this morning
        car = cars["LT-104-LV"]
        a = depart(agreement(car, "Hervé Tchinda", self.now - dt.timedelta(days=3), 3, branch_out=dla), car.mileage)
        Agreement.objects.filter(pk=a.pk).update(planned_end=self.now - dt.timedelta(hours=5))
        # Reservations: confirmed with options, one pending
        r = self.mk("vehicle_rental", Reservation, customer=_contact(self.e, "Awa Bello"), driver=drivers["Awa Bello"],
                    category=cats["suv"], branch_out=dla, branch_in=yde, channel="phone",
                    start=self.now + dt.timedelta(days=5), end=self.now + dt.timedelta(days=12))
        r.extras.add(extras["scdw"], extras["driver"])
        reservation_flow.run(r, "confirm", actor=self.u)
        self.mk("vehicle_rental", Reservation, customer=_contact(self.e, "Hôtel La Falaise"), category=cats["van"],
                branch_out=dla, start=self.now + dt.timedelta(days=2), end=self.now + dt.timedelta(days=3),
                channel="partner")
        # Fleet: transfer on the road, a vehicle in the workshop, an incident with the insurer
        t = Transfer.objects.create(entity=self.e, vehicle=cars["LT-301-LV"], origin=dla, destination=yde,
                                    planned_at=self.now - dt.timedelta(hours=3), created_by=self.u)
        transfer_flow.run(t, "depart", actor=self.u)
        fleet_flow.run(cars["LT-103-LV"], "maintenance", actor=self.u,
                       data={"reason": "Vidange et plaquettes avant", "kind": "service",
                             "expected_end": (self.today + dt.timedelta(days=2)).isoformat()})
        Incident.objects.create(entity=self.e, vehicle=cars["LT-202-LV"], kind="accident",
                                occurred_at=self.now - dt.timedelta(days=20), place="Carrefour Warda, Yaoundé",
                                description="Accrochage à l'arrêt, aile avant droite", third_party="Taxi CE-4471-B",
                                police_report="PV-YDE-2026-5521", insurer_ref="SIN-ACT-88213",
                                estimated_cost=D("180000"), status="insurer", created_by=self.u)

    # ── 64 Transport de voyageurs ─────────────────────────────────────────────────────────
    def passenger_transport(self):
        """64 v0.2: v0.1 network and sales, then classes, documents, crews, timetables, a completed trip with
        parcels waiting at Yaoundé, baggage, holds, station remittance, complaint, incident and expenses."""
        from modules.passenger_transport import services as s
        from modules.passenger_transport.models import (
            Baggage,
            Bus,
            BusDocument,
            CashRemittance,
            Complaint,
            CrewMember,
            Line,
            Parcel,
            SeatLayout,
            Station,
            Timetable,
            TravelClass,
            Trip,
            TripCrew,
            TripExpense,
            TripIncident,
        )
        from modules.passenger_transport.workflows import parcel_flow, remittance_flow, trip_flow

        if self.skip("passenger_transport", CrewMember):
            return
        self._passenger_v01()
        self.defaults("passenger_transport")
        st = {x.code: x for x in Station.objects.filter(entity=self.e)}
        dy = Line.objects.get(entity=self.e, code="DY")
        Line.objects.filter(entity=self.e, code="DY").update(distance_km=245)
        vip, classic = (TravelClass.objects.get(entity=self.e, code=c) for c in ("vip", "classic"))
        c70 = SeatLayout.objects.get(entity=self.e, code="coach70")
        Bus.objects.filter(entity=self.e, plate="LT-777-TR").update(travel_class=classic, layout=c70, make="Yutong")
        Bus.objects.filter(entity=self.e, plate="LT-778-TR").update(travel_class=vip, make="Toyota Coaster")
        third = Bus.objects.filter(entity=self.e, plate="LT-779-TR").first() or self.mk(
            "passenger_transport", Bus, plate="LT-779-TR", seats=70, make="Yutong")
        for b in Bus.objects.filter(entity=self.e):
            for kind, days in (("insurance", 180), ("inspection", 90), ("licence", 300)):
                BusDocument.objects.get_or_create(entity=self.e, bus=b, kind=kind, defaults={
                    "reference": f"{kind[:3].upper()}-{b.plate}", "valid_until": self.today + dt.timedelta(days)})
        far = self.today + dt.timedelta(days=900)
        crew = {n: CrewMember.objects.create(entity=self.e, full_name=n, role=r, licence_number=lic,
                                             licence_category="D" if r == "driver" else "", licence_expires=far
                                             if r == "driver" else None, medical_until=far, created_by=self.u)
                for n, r, lic in (("Joseph Mbappe", "driver", "D-55120"), ("Alain Tchouta", "driver", "D-40871"),
                                  ("Roger Ewondo", "driver", "D-61230"), ("Mireille Atangana", "attendant", ""))}
        Timetable.objects.create(entity=self.e, line=dy, departure_time=dt.time(6, 30), bus=third,
                                 valid_from=self.today, created_by=self.u)
        Timetable.objects.create(entity=self.e, line=dy, departure_time=dt.time(18, 0), weekdays="12345",
                                 bus=third, valid_from=self.today, created_by=self.u)
        s.generate_trips(entity_id=self.e.pk, days=7, actor=self.u)
        for t in Trip.objects.filter(entity=self.e, status__in=["scheduled", "boarding"]):
            if not t.crew.exists():
                TripCrew.objects.create(entity=self.e, trip=t, member=crew["Joseph Mbappe" if t.departure.hour < 12
                                                                         else "Alain Tchouta"],
                                        driving_minutes=240)
        # A trip done this morning: passengers, baggage, parcels now waiting at Yaoundé, one already collected
        done = Trip.objects.create(entity=self.e, line=dy, bus=Bus.objects.get(entity=self.e, plate="LT-778-TR"),
                                   departure=self.now + dt.timedelta(hours=1), created_by=self.u)
        TripCrew.objects.create(entity=self.e, trip=done, member=crew["Roger Ewondo"], driving_minutes=240)
        TripCrew.objects.create(entity=self.e, trip=done, member=crew["Mireille Atangana"])
        sold = [s.sell_ticket(trip=done, origin_id=st["dla"].pk, destination_id=st["yde"].pk, passenger_name=n,
                              actor=self.u, id_document=f"CNI-2{i:05d}") for i, n in enumerate(
            ["Nadège Owona", "Thierry Mvondo", "Esther Bilong", "Rodrigue Nana"])]
        b = Baggage(entity=self.e, ticket=sold[0], weight_kg=D("34"), pieces=2, created_by=self.u)
        s.validate_baggage(b)
        b.save()
        s.pay_baggage(b, self.u, {})
        sender = _contact(self.e, "Pharmacie du Littoral", kind="company")
        parcels = []
        for desc, kg in (("Médicaments (carton)", "6"), ("Documents administratifs", "1"), ("Pièces moto", "9")):
            p = self.mk("passenger_transport", Parcel, trip=done, sender=sender, receiver_name="Clinique de l'Espoir",
                        receiver_phone="699554411", origin=st["dla"], destination=st["yde"], description=desc,
                        weight_kg=D(kg), declared_value=D(45000))
            s.invoice_parcel(p, self.u, {})
            parcels.append(p)
        trip_flow.run(done, "board", actor=self.u)
        for t in sold[:3]:
            s.scan(done, self.u, {"ticket_number": t.number})
        trip_flow.run(done, "depart", actor=self.u)
        TripIncident.objects.create(entity=self.e, trip=done, kind="control", occurred_at=self.now,
                                    place="Péage d'Édéa", delay_minutes=20, description="Contrôle de gendarmerie",
                                    created_by=self.u)
        Trip.objects.filter(pk=done.pk).update(delay_minutes=20)
        trip_flow.run(Trip.objects.get(pk=done.pk), "arrive", actor=self.u, data={"km": 245})
        p0 = Parcel.objects.get(pk=parcels[0].pk)
        parcel_flow.run(p0, "deliver", actor=self.u, data={"pickup_code": p0.pickup_code})
        for kind, amount in (("fuel", "65000"), ("toll", "1000"), ("allowance", "10000")):
            TripExpense.objects.create(entity=self.e, trip=done, kind=kind, amount=D(amount), created_by=self.u)
        # Phone hold on tomorrow's first trip, remittance of the day, a complaint
        nxt = Trip.objects.filter(entity=self.e, status="scheduled", line=dy).order_by("departure").first()
        if nxt:
            s.hold_seat(nxt, self.u, {"origin_id": st["dla"].pk, "destination_id": st["yde"].pk,
                                      "passenger_name": "Brice Onana", "passenger_phone": "677889900"})
        r = CashRemittance(entity=self.e, station=st["dla"], day=self.today, agent=self.u, declared=D("0"),
                           bank_ref="VERS-DLA-001", created_by=self.u)
        s.validate_remittance(r)
        r.declared = r.expected - D("1500")
        s.validate_remittance(r)
        r.save()
        remittance_flow.run(r, "dispute", actor=self.u, data={"reason": "Billet remboursé en espèces sans bon"})
        c = Complaint(entity=self.e, kind="delay", ticket=sold[1], customer_name="Thierry Mvondo",
                      customer_phone="690112233", description="Arrivée avec 20 minutes de retard, rendez-vous manqué.",
                      created_by=self.u)
        s.validate_complaint(c)
        c.save()

    def _passenger_v01(self):
        from modules.passenger_transport import services as s
        from modules.passenger_transport.models import Bus, Fare, Line, LineStop, Parcel, Station, Trip
        from modules.passenger_transport.workflows import trip_flow

        if Station.objects.filter(entity=self.e).exists():
            return
        self.defaults("passenger_transport")
        st = {c: self.mk("passenger_transport", Station, code=c, name=n, city=n)
              for c, n in (("dla", "Douala"), ("eda", "Edéa"), ("yde", "Yaoundé"), ("baf", "Bafoussam"))}
        dy = self.mk("passenger_transport", Line, code="DY", name="Douala – Yaoundé")
        for i, (c, mins) in enumerate((("dla", 0), ("eda", 75), ("yde", 240))):
            LineStop.objects.create(entity=self.e, line=dy, station=st[c], order=i, minutes_from_start=mins)
        for o, d, p in (("dla", "eda", 2000), ("eda", "yde", 4000), ("dla", "yde", 5000)):
            Fare.objects.create(entity=self.e, line=dy, origin=st[o], destination=st[d], price=D(p))
        db = self.mk("passenger_transport", Line, code="DB", name="Douala – Bafoussam")
        for i, c in enumerate(("dla", "baf")):
            LineStop.objects.create(entity=self.e, line=db, station=st[c], order=i, minutes_from_start=i * 300)
        Fare.objects.create(entity=self.e, line=db, origin=st["dla"], destination=st["baf"], price=D(6000))
        buses = [self.mk("passenger_transport", Bus, plate=p, seats=n, comfort=c)
                 for p, n, c in (("LT-777-TR", 70, "standard"), ("LT-778-TR", 35, "vip"))]
        names = ["Paul Essomba", "Chantal Ngono", "Ibrahim Moussa", "Sandrine Fotso", "Didier Abena",
                 "Grace Manga", "Yves Kamga", "Aïcha Bouba"]
        departure = (self.now + dt.timedelta(days=1)).replace(hour=7, minute=0, second=0)
        trips = [Trip.objects.create(entity=self.e, line=dy, bus=buses[0], departure=departure),
                 Trip.objects.create(entity=self.e, line=dy, bus=buses[1], departure=departure.replace(hour=14)),
                 Trip.objects.create(entity=self.e, line=db, bus=buses[0], departure=departure + dt.timedelta(1))]
        for i, n in enumerate(names):
            o, d = (("dla", "yde"), ("dla", "eda"), ("eda", "yde"))[i % 3]
            s.sell_ticket(trip=trips[i % 2], origin_id=st[o].pk, destination_id=st[d].pk, passenger_name=n,
                          actor=self.u, id_document=f"CNI-{100245 + i}", passenger_phone=f"6990{i:05d}")
        s.sell_ticket(trip=trips[2], origin_id=st["dla"].pk, destination_id=st["baf"].pk, passenger_name=names[0],
                      actor=self.u, id_document="CNI-100245")
        sender = _contact(self.e, "Quincaillerie du Wouri", kind="company")
        for desc, kg in (("Carton de pièces détachées", "8"), ("Sac de vêtements", "5")):
            p = self.mk("passenger_transport", Parcel, trip=trips[0], sender=sender, receiver_name="Ets Fouda",
                        receiver_phone="677112233", origin=st["dla"], destination=st["yde"], description=desc,
                        weight_kg=D(kg), declared_value=D(30000))
            s.invoice_parcel(p, self.u, {})
        trip_flow.run(trips[0], "board", actor=self.u)

    # ── 65 Transit / logistique ───────────────────────────────────────────────────────────
    def freight_forwarding(self):
        """65 v0.2: v0.1 files, then a line with tiered free time, a terminal, HS tariff, a quotation accepted
        into a file with documents, packages, advance, a released file out for delivery, subcontract, claim."""
        from modules.freight_forwarding.models import (
            Advance,
            CargoClaim,
            Carrier,
            Charge,
            Container,
            CustomsRegime,
            FreeTimeRule,
            Haulage,
            HsCode,
            Package,
            Place,
            Quotation,
            QuotationLine,
            Shipment,
            Subcontract,
            Terminal,
        )
        from modules.freight_forwarding.workflows import (
            claim_flow,
            haulage_flow,
            quotation_flow,
            shipment_flow,
            subcontract_flow,
        )

        if self.skip("freight_forwarding", Quotation):
            return
        self.defaults("freight_forwarding")
        if not Shipment.objects.filter(entity=self.e).exists():
            self._freight_v01()
        # Lines, free time (examples without legal value), terminal, tariff
        cma = Carrier.objects.create(entity=self.e, code="CMA", name="CMA CGM", mode="sea", scac="CMDU")
        msc = Carrier.objects.create(entity=self.e, code="MSC", name="MSC", mode="sea", scac="MSCU")
        for line in (cma, msc):
            for size, r in (("20", D(12000)), ("40", D(24000))):
                FreeTimeRule.objects.create(entity=self.e, carrier=line, kind="demurrage", size=size, free_days=10,
                                            rate=r, tier_days=10, rate_after=r * 2)
                FreeTimeRule.objects.create(entity=self.e, carrier=line, kind="detention", size=size, free_days=7,
                                            rate=r / 2, tier_days=30)
        dla = Place.objects.get(entity=self.e, code="CMDLA")
        term = Terminal.objects.create(entity=self.e, code="DIT", name="Terminal à conteneurs de Douala", place=dla,
                                       storage_free_days=7, storage_rate_20=D(6000), storage_rate_40=D(12000))
        for code, desc, duty in (("85171300", "Téléphones intelligents", 10), ("84795000", "Robots industriels", 5),
                                 ("22030000", "Bières de malt", 30), ("09011100", "Café non torréfié", 0)):
            HsCode.objects.create(entity=self.e, code=code, description=desc, duty_rate=D(duty),
                                  vat_rate=D("19.25"), other_taxes_rate=D(2))
        Shipment.objects.filter(entity=self.e, mode="sea").update(terminal=term)
        Shipment.objects.filter(entity=self.e, transport_document__startswith="MSCU").update(carrier_ref=msc)
        Shipment.objects.filter(entity=self.e, transport_document__startswith="COSU").update(carrier_ref=cma)
        # Quotation accepted → file IM4 with documents, packages, advance
        cust = _contact(self.e, "Pharma Distribution Cameroun", kind="company")
        q = self.mk("freight_forwarding", Quotation, customer=cust, origin="Le Havre", destination="Douala",
                    mode="sea", incoterm="FOB", goods_description="Médicaments (2 x 20')")
        for kind, label, cost, amount in (("freight", "Fret maritime Le Havre → Douala", 2400000, 2700000),
                                          ("disbursement", "Droits et taxes (estimation)", 0, 3800000),
                                          ("service", "Honoraires de transit", 0, 350000),
                                          ("service", "Transport Port → Bonabéri", 180000, 240000)):
            QuotationLine.objects.create(entity=self.e, quotation=q, kind=kind, label=label, cost=D(cost),
                                         amount=D(amount))
        quotation_flow.run(q, "send", actor=self.u)
        q = quotation_flow.run(q, "accept", actor=self.u)
        f = q.shipment
        f.regime = CustomsRegime.objects.get(entity=self.e, code="IM4")
        f.carrier_ref, f.terminal, f.port_of_discharge = cma, term, dla
        f.transport_document, f.carrier, f.eta = "CMDU4412098871", "CMA CGM Africa Four", self.today + dt.timedelta(5)
        f.save()
        Package.objects.create(entity=self.e, shipment=f, kind="pallet", count=24, gross_weight_kg=D(14800),
                               volume_m3=D("52.0"), marks="PDC 1-24")
        shipment_flow.run(f, "documents", actor=self.u)
        f.documents.filter(doc_type__code__in=("bl", "invoice")).update(state="received", received_on=self.today)
        Advance.objects.create(entity=self.e, shipment=f, received_on=self.today, amount=D(4000000),
                               method="transfer", reference="VIR-PDC-1182")
        # Released file out for delivery, subcontract, claim
        rel = self.mk("freight_forwarding", Shipment, customer=_contact(self.e, "Brasseries Équatoriales",
                      kind="company"), origin="Anvers", destination="Douala", mode="sea", incoterm="CFR",
                      carrier_ref=msc, terminal=term, transport_document="MSCU7781199002", carrier="MSC Abidjan",
                      eta=self.ago(14), arrived_on=self.ago(13), goods_description="Malt (sacs)",
                      goods_value=D(26000000))
        rel.status = "released"
        rel.save(update_fields=["status"])
        box = self.mk("freight_forwarding", Container, shipment=rel, number="CSQU3054383", type="20DV",
                      discharged_on=self.ago(12))
        h = Haulage.objects.create(entity=self.e, shipment=rel, container=box, truck_plate="LT-552-AB",
                                   driver_name="Paul Ekane", delivery_address="Brasserie, zone de Bassa",
                                   planned_on=self.today, cost=D(150000))
        haulage_flow.run(h, "depart", actor=self.u)
        sc = Subcontract.objects.create(entity=self.e, shipment=rel, supplier=_contact(self.e, "Manutention Wouri",
                                        kind="company"), service="Dépotage et manutention", cost=D(90000),
                                        resale_price=D(120000))
        subcontract_flow.run(sc, "done", actor=self.u, data={"supplier_invoice": "MW-2026-311"})
        done = Shipment.objects.filter(entity=self.e, status="closed").first()
        if done:
            cl = CargoClaim.objects.create(entity=self.e, shipment=done, kind="damage", against="carrier",
                                           found_on=self.ago(20), description="Cartons écrasés à l'ouverture",
                                           amount_claimed=D(450000))
            claim_flow.run(cl, "file", actor=self.u)
        Charge.objects.filter(entity=self.e, kind="disbursement", cost=0).update(cost=models.F("amount"))

    def _freight_v01(self):
        from modules.freight_forwarding.models import Charge, Container, Declaration, DeclarationLine, Shipment
        from modules.freight_forwarding.workflows import declaration_flow, shipment_flow

        imp = _contact(self.e, "Import Électronique SARL", kind="company")
        done = self.mk("freight_forwarding", Shipment, customer=imp, origin="Shanghai", destination="Douala",
                       mode="sea", incoterm="CIF", transport_document="COSU6234518870", carrier="CMA CGM Kribi",
                       eta=self.ago(25), arrived_on=self.ago(24), goods_description="Téléphones et accessoires",
                       goods_value=D(18000000))
        Container.objects.create(entity=self.e, shipment=done, number="CSQU3054383", type="40DV", seal="SL-88231",
                                 gross_weight_kg=D("12400"), free_days=10, discharged_on=self.ago(23),
                                 returned_on=self.ago(9))
        decl = Declaration.objects.create(entity=self.e, shipment=done)
        DeclarationLine.objects.create(entity=self.e, declaration=decl, hs_code="85171300", description="Téléphones",
                                       origin_country="CN", customs_value=D(15000000), duty_rate=D(10),
                                       vat_rate=D("19.25"), other_taxes_rate=D(2))
        DeclarationLine.objects.create(entity=self.e, declaration=decl, hs_code="85044090", description="Chargeurs",
                                       origin_country="CN", customs_value=D(3000000), duty_rate=D(20),
                                       vat_rate=D("19.25"), other_taxes_rate=D(2))
        for step in ("documents", "declare"):
            shipment_flow.run(done, step, actor=self.u)
        declaration_flow.run(decl, "lodge", actor=self.u, data={"customs_reference": "DLA-C-2026-118274"})
        declaration_flow.run(decl, "assess", actor=self.u)
        declaration_flow.run(decl, "pay", actor=self.u, data={"receipt": "Q-2026-55120"})
        shipment_flow.run(done, "release", actor=self.u)
        shipment_flow.run(done, "deliver", actor=self.u)
        Charge.objects.create(entity=self.e, shipment=done, kind="service", label="Honoraires de transit",
                              amount=D(250000))
        shipment_flow.run(done, "close", actor=self.u)
        live = self.mk("freight_forwarding", Shipment, customer=_contact(self.e, "Brasseries Équatoriales",
                       kind="company"), origin="Anvers", destination="Douala", mode="sea", incoterm="FOB",
                       transport_document="MSCU7781123401", carrier="MSC Lagos", eta=self.today + dt.timedelta(days=6),
                       goods_description="Pièces de ligne d'embouteillage", goods_value=D(42000000))
        Container.objects.create(entity=self.e, shipment=live, number="MSKU1234565", type="20DV", free_days=10)
        shipment_flow.run(live, "documents", actor=self.u)
        self.mk("freight_forwarding", Shipment, customer=imp, direction="export", origin="Douala (aéroport)",
                destination="Paris CDG", mode="air", incoterm="FCA", transport_document="057-11223344",
                carrier="Air France AF 901", eta=self.today + dt.timedelta(days=2),
                goods_description="Échantillons de café", goods_value=D(1500000))

    # ── 92 Entrepôt pour tiers ────────────────────────────────────────────────────────────
    def warehousing(self):
        """92 v0.2: v0.1 client and flows, then zones, a dock, a cold client, an ASN with discrepancies and guided
        put-away, a wave with pick tasks and SSCC parcels, a cycle count, value-added services and a statement."""
        from modules.stock.services import default_warehouse
        from modules.warehousing import services as s
        from modules.warehousing.models import (
            DiscrepancyReason,
            Item,
            Location,
            LocationType,
            Order,
            OrderLine,
            Parcel,
            PutawayTask,
            Receipt,
            ReceiptLine,
            StorageAgreement,
            TariffLine,
            ValueAddedService,
            Wave,
            Zone,
        )
        from modules.warehousing.workflows import (
            agreement_flow,
            count_flow,
            discrepancy_flow,
            order_flow,
            putaway_flow,
            receipt_flow,
            wave_flow,
        )

        if self.skip("warehousing", Zone):
            return
        self.defaults("warehousing")
        if not StorageAgreement.objects.filter(entity=self.e).exists():
            self._warehousing_v01()
        wh = default_warehouse(self.e)
        amb = Zone.objects.create(entity=self.e, code="AMB", name="Ambiant", warehouse=wh, kind="ambient",
                                  area_m2=D(1200))
        cold = Zone.objects.create(entity=self.e, code="FROID", name="Chambre froide", warehouse=wh, kind="cold",
                                   area_m2=D(150))
        quar = Zone.objects.create(entity=self.e, code="QUAR", name="Quarantaine", warehouse=wh, kind="quarantine",
                                   area_m2=D(40))
        Location.objects.filter(entity=self.e, zone__isnull=True).exclude(kind="dock").update(zone=amb)
        rack = LocationType.objects.get(entity=self.e, code="rack")
        dock = self.mk("warehousing", Location, warehouse=wh, code="QUAI-1", kind="dock", capacity_pallets=20,
                       type=LocationType.objects.get(entity=self.e, code="dock"))
        for lvl in (1, 2):
            self.mk("warehousing", Location, warehouse=wh, zone=cold, type=rack, code=f"F-01-{lvl}", aisle="F",
                    rack="01", level=str(lvl), capacity_pallets=2, max_weight_kg=D(1000))
        self.mk("warehousing", Location, warehouse=wh, zone=quar, code="Q-01", kind="floor", capacity_pallets=6)
        # Pharmaceutical client in the cold room
        pharma = _contact(self.e, "Pharma Distribution Cameroun", kind="company")
        agr = self.mk("warehousing", StorageAgreement, customer=pharma, reference="CT-PDC-2026",
                      start_date=self.ago(60), pallet_day_rate=D(1500), handling_in_rate=D(25),
                      handling_out_rate=D(25), minimum_monthly=D(150000), liability_limit=D(5000))
        agreement_flow.run(agr, "activate", actor=self.u)
        TariffLine.objects.create(entity=self.e, agreement=agr, kind="order", label="Commande expédiée",
                                  rate=D(2500))
        TariffLine.objects.create(entity=self.e, agreement=agr, kind="pick_line", label="Ligne préparée",
                                  rate=D(300))
        label = TariffLine.objects.create(entity=self.e, agreement=agr, kind="service", label="Étiquetage",
                                          rate=D(50))
        vax = self.mk("warehousing", Item, customer=pharma, sku="VAX-10", description="Vaccin (boîte de 10)",
                      barcode="6181100000030", units_per_pallet=400, units_per_carton=40, unit_weight_kg=D("0.4"),
                      storage_condition="cold", tracks_expiry=True, min_shelf_life_days=90)
        r = self.mk("warehousing", Receipt, customer=pharma, asn_reference="ASN-PDC-0098", expected_on=self.today,
                    dock=dock, carrier_reference="CMDU4412098871")
        ReceiptLine.objects.create(entity=self.e, receipt=r, item=vax, expected_quantity=D(800),
                                   received_quantity=D(780), damaged_quantity=D(20), lot="VX2611",
                                   expiry_date=self.today + dt.timedelta(days=540))
        receipt_flow.run(r, "arrive", actor=self.u, data={"truck_plate": "LT-882-CD", "seal": "SL-5520"})
        receipt_flow.run(r, "receive", actor=self.u)
        for d in r.discrepancies.all():
            d.reason = DiscrepancyReason.objects.get(entity=self.e, code="damaged" if d.kind == "damaged" else "short")
            d.save(update_fields=["reason"])
        discrepancy_flow.run(r.discrepancies.filter(kind="damaged").first(), "notify", actor=self.u)
        task = PutawayTask.objects.filter(receipt=r).first()
        if task and task.suggested_id:
            putaway_flow.run(task, "done", actor=self.u)
        # Wave of two beer orders, picked and packed in SSCC parcels
        client = Item.objects.get(entity=self.e, sku="BIERE-65").customer
        beer = Item.objects.get(entity=self.e, sku="BIERE-65")
        wave = self.mk("warehousing", Wave, planned_on=self.today, carrier="Tournée Douala Nord")
        orders = []
        for who, qty in (("Bar Le Wouri", 30), ("Snack La Côte", 20)):
            o = self.mk("warehousing", Order, customer=client, consignee=who, address="Douala", wave=wave,
                        requested_on=self.today)
            OrderLine.objects.create(entity=self.e, order=o, item=beer, quantity=D(qty))
            orders.append(o)
        wave_flow.run(wave, "release", actor=self.u)
        first = Order.objects.get(pk=orders[0].pk)
        first = order_flow.run(first, "pick", actor=self.u)
        Parcel.objects.create(entity=self.e, order=first, kind="pallet", weight_kg=D(540), contents="30 casiers")
        ValueAddedService.objects.create(entity=self.e, agreement=agr, tariff=label, date=self.today,
                                         quantity=D(780), receipt=r, note="Étiquettes lot / péremption")
        # Cycle count of the ambient zone, started
        c = self.mk("warehousing", self._model("CycleCount"), zone=amb, planned_on=self.today)
        count_flow.run(c, "start", actor=self.u)
        # Statement of the beer client for last month
        beer_agr = StorageAgreement.objects.filter(entity=self.e, customer=client, status="active").first()
        if beer_agr and beer_agr.billed_until is None:
            s.bill_period(beer_agr, self.u, {"start": self.ago(30).isoformat(), "end": self.ago(1).isoformat()})

    def _model(self, name):
        from django.apps import apps as django_apps

        return django_apps.get_model("omni_warehousing", name)

    def _warehousing_v01(self):
        from modules.stock.services import default_warehouse
        from modules.warehousing import services as s
        from modules.warehousing.models import Item, Location, Order, OrderLine, Receipt, ReceiptLine, StorageAgreement
        from modules.warehousing.workflows import agreement_flow, order_flow, receipt_flow

        client = _contact(self.e, "Brasseries Équatoriales", kind="company")
        agr = self.mk("warehousing", StorageAgreement, customer=client, pallet_day_rate=D(500), handling_in_rate=D(10),
                      handling_out_rate=D(10))
        agreement_flow.run(agr, "activate", actor=self.u)
        wh = default_warehouse(self.e)
        locs = [self.mk("warehousing", Location, warehouse=wh, code=f"A-0{a}-{lvl}", capacity_pallets=4)
                for a in (1, 2) for lvl in (1, 2, 3)]
        beer = self.mk("warehousing", Item, customer=client, sku="BIERE-65", description="Bière blonde 65 cl (casier)",
                       units_per_pallet=60, tracks_expiry=True, barcode="6181100000016")
        water = self.mk("warehousing", Item, customer=client, sku="EAU-150", description="Eau minérale 1,5 L (pack)",
                        units_per_pallet=80, barcode="6181100000023")
        batches = ((beer, "180", locs[0], 200, 30), (beer, "120", locs[1], 120, 12), (water, "240", locs[3], None, 8))
        for n, (item, qty, loc, exp, days) in enumerate(batches):
            r = self.mk("warehousing", Receipt, customer=client, expected_on=self.ago(days),
                        carrier_reference=f"BL-{4410 + n}")
            ReceiptLine.objects.create(entity=self.e, receipt=r, item=item, expected_quantity=D(qty), location=loc,
                                       lot=f"L{2612 + n}",
                                       expiry_date=self.today + dt.timedelta(days=exp) if exp else None)
            receipt_flow.run(r, "receive", actor=self.u)
        o = self.mk("warehousing", Order, customer=client, consignee="Dépôt de Bonabéri",
                    address="Bonabéri, Douala")
        OrderLine.objects.create(entity=self.e, order=o, item=beer, quantity=D(90))
        order_flow.run(o, "pick", actor=self.u)
        o2 = self.mk("warehousing", Order, customer=client, consignee="Supermarché Akwa", address="Akwa, Douala")
        OrderLine.objects.create(entity=self.e, order=o2, item=water, quantity=D(40))
        s.pallet_days(entity_id=self.e.pk, customer_id=client.pk, start=self.ago(30), end=self.today)

    # ── 93 Coursier ───────────────────────────────────────────────────────────────────────
    SPOTS = {"Akwa": (D("4.0511"), D("9.7679")), "Bonapriso": (D("4.0300"), D("9.6950")),
             "Bonanjo": (D("4.0420"), D("9.6900")), "Deïdo": (D("4.0640"), D("9.7120")),
             "Bali": (D("4.0400"), D("9.7000"))}

    def courier(self):
        """93 v0.2: v0.1 riders and orders, then zones and fares, documents, a merchant, an express order with
        stops, a planned route, an incident, a disputed remittance, payouts and a rating."""
        from modules.courier import services as s
        from modules.courier.models import (
            Courier,
            CourierDocument,
            CourierOrder,
            CourierPayout,
            Incident,
            IncidentType,
            Merchant,
            Rating,
            Route,
            ServiceLevel,
            Stop,
            Zone,
            ZoneFare,
        )
        from modules.courier.workflows import order_flow, route_flow

        if self.skip("courier", Zone):
            return
        self.defaults("courier")
        spots = self.SPOTS
        if not Courier.objects.filter(entity=self.e).exists():
            self._courier_v01()
        zones = {n: Zone.objects.create(entity=self.e, code=n.upper()[:6], name=n, lat=p[0], lng=p[1],
                                        radius_km=D("1.2")) for n, p in spots.items()}
        for a, b, price in (("Akwa", "Bonapriso", 1500), ("Akwa", "Bonanjo", 1200), ("Akwa", "Deïdo", 1200),
                            ("Bonanjo", "Bali", 1000), ("Bonapriso", "Bali", 1000)):
            ZoneFare.objects.create(entity=self.e, from_zone=zones[a], to_zone=zones[b], price=D(price))
        riders = list(Courier.objects.filter(entity=self.e).order_by("pk"))
        for n, c in enumerate(riders):
            if not c.documents.filter(kind="licence").exists():
                CourierDocument.objects.create(entity=self.e, courier=c, kind="licence", number=f"CM-A-{77120 + n}",
                                               expires_on=self.today + dt.timedelta(days=700 - 300 * n))
            CourierDocument.objects.create(entity=self.e, courier=c, kind="insurance", number=f"ASS-{5510 + n}",
                                           expires_on=self.today + dt.timedelta(days=20 + 90 * n))
            Courier.objects.filter(pk=c.pk).update(home_zone=zones[["Akwa", "Bonanjo", "Deïdo"][n % 3]],
                                                   commission_rate=D(10), cash_limit=D(150000))
        shop_contact = _contact(self.e, "Boutique Akwa Mode", kind="company")
        shop = Merchant.objects.create(entity=self.e, contact=shop_contact, billing="from_cod", cod_fee_rate=D("1.5"),
                                       payout_phone="699887766")
        CourierOrder.objects.filter(entity=self.e, customer=shop_contact).update(merchant=shop)
        express = ServiceLevel.objects.get(entity=self.e, code="express")

        def new(src, dst, who, cod="0", **kw):
            return self.mk("courier", CourierOrder, customer=shop_contact, merchant=shop,
                           pickup_address=f"{src}, Douala", pickup_lat=spots[src][0], pickup_lng=spots[src][1],
                           dropoff_address=f"{dst}, Douala", dropoff_lat=spots[dst][0], dropoff_lng=spots[dst][1],
                           recipient_name=who, recipient_phone="677000222", description="Colis", cod_amount=D(cod),
                           **kw)

        # Express order with a stop
        multi = new("Akwa", "Bonapriso", "Hélène Mbarga", "18000", service_level=express, weight_kg=D(3))
        Stop.objects.create(entity=self.e, order=multi, sequence=1, address="Bonanjo, Douala",
                            lat=spots["Bonanjo"][0], lng=spots["Bonanjo"][1], contact_name="Paul Essomba",
                            cod_amount=D(7000))
        # Planned route of the afternoon
        r = self.mk("courier", Route, courier=riders[1], date=self.today, zone=zones["Bonanjo"])
        for dst, who in (("Bali", "Carine Ngono"), ("Bonapriso", "Yves Mballa"), ("Akwa", "Nadège Fouda")):
            new("Bonanjo", dst, who, "9000", route=r)
        route_flow.run(r, "start", actor=self.u)
        # Failed order with an incident
        lost = order_flow.run(new("Deïdo", "Bali", "Client absent"), "assign", actor=self.u,
                              data={"courier_id": riders[2].pk})
        Incident.objects.create(entity=self.e, order=lost, type=IncidentType.objects.get(entity=self.e, code="absent"),
                                at=self.now, note="Trois appels sans réponse")
        order_flow.run(lost, "fail", actor=self.u, data={"reason": "Destinataire absent"})
        # Cash: one disputed remittance, a courier payout, a rating
        delivered = CourierOrder.objects.filter(entity=self.e, status="delivered").first()
        if delivered:
            s.remit(delivered.courier, self.u, {"received": str(delivered.cod_amount - 2000)})
            Rating.objects.create(entity=self.e, order=delivered, score=4, comment="Rapide, un peu en retard")
            cp = CourierPayout(entity=self.e, courier=delivered.courier, start=self.ago(7), end=self.today)
            s.validate_courier_payout(cp)
            cp.save()

    def _courier_v01(self):
        from modules.courier import services as s
        from modules.courier.models import Courier, CourierDocument, CourierOrder
        from modules.courier.workflows import courier_flow, order_flow

        spots = self.SPOTS
        riders = []
        for name, phone, where in (("Rodrigue Nkoulou", "690112233", "Akwa"), ("Fabrice Owona", "691223344",
                                                                                "Bonanjo"),
                                   ("Brice Kamdem", "692334455", "Deïdo")):
            c = self.mk("courier", Courier, name=name, phone=phone, vehicle="moto")
            CourierDocument.objects.create(entity=self.e, courier=c, kind="licence", number=f"CM-{phone}",
                                           expires_on=self.today + dt.timedelta(days=900))
            courier_flow.run(c, "start_shift", actor=self.u)
            Courier.objects.filter(pk=c.pk).update(lat=spots[where][0], lng=spots[where][1], seen_at=self.now)
            riders.append(c)
        shop = _contact(self.e, "Boutique Akwa Mode", kind="company")

        def order(src, dst, who, cod="0"):
            o = self.mk("courier", CourierOrder, customer=shop, pickup_address=f"{src}, Douala",
                        pickup_lat=spots[src][0], pickup_lng=spots[src][1], dropoff_address=f"{dst}, Douala",
                        dropoff_lat=spots[dst][0], dropoff_lng=spots[dst][1], recipient_name=who,
                        recipient_phone="677000111", description="Colis vêtements", cod_amount=D(cod))
            return o

        delivered = order_flow.run(order("Akwa", "Bonapriso", "Esther Mvondo", "25000"), "assign", actor=self.u)
        order_flow.run(delivered, "pickup", actor=self.u)
        order_flow.run(delivered, "deliver", actor=self.u,
                       data={"code": CourierOrder.objects.get(pk=delivered.pk).delivery_code})
        moving = order_flow.run(order("Bonanjo", "Bali", "Alain Tchoua"), "assign", actor=self.u)
        order_flow.run(moving, "pickup", actor=self.u)
        order_flow.run(order("Deïdo", "Akwa", "Julie Ndzana", "12000"), "assign", actor=self.u)
        order("Akwa", "Deïdo", "Samuel Eto")
        s.ping(Courier.objects.get(pk=moving.courier_id), self.u, {"lat": "4.0410", "lng": "9.6960"})
