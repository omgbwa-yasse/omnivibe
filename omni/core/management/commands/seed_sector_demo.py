"""Demo data of the 27 sector modules built on omni/sector.py (commerce, services, real estate, base apps).

Idempotent: a module that already has data in the entity is skipped. Records are created directly with
realistic Cameroonian names, prices in XAF and states spread over the life cycle, so each screen and
dashboard has something to show. One module failing does not stop the others."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal as D

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from omni.core.models import Entity

from .seed_education_demo import _contact

MODULES = (
    "purchases",
    "appointments",
    "subscriptions",
    "memberships",
    "shop",
    "restaurant",
    "bakery",
    "fuel_station",
    "hardware_store",
    "wholesale",
    "car_dealer",
    "catering",
    "hotel",
    "beauty_salon",
    "gym",
    "events",
    "travel_agency",
    "sports_club",
    "cinema",
    "leisure_park",
    "laundry",
    "funeral",
    "repair_shop",
    "property_rental",
    "real_estate_agency",
    "construction",
    "condominium",
)


class Command(BaseCommand):
    help = "Seed the sector modules (shop, restaurant, hotel, real estate…) with realistic data (entity 1)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=1)

    def handle(self, *args, entity: int = 1, **opts):
        self.e = Entity.objects.get(pk=entity)
        self.u = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
        self.today = timezone.localdate()
        for name in MODULES:
            if not apps.is_installed(f"modules.{name}"):
                continue
            try:
                with transaction.atomic():
                    done = getattr(self, name)()
                self.stdout.write(f"{name}: {'data already present, skipped' if done is False else 'ok'}")
            except Exception as exc:  # noqa: BLE001 — report and go on with the next module
                self.stdout.write(self.style.ERROR(f"{name}: {type(exc).__name__}: {exc}"))

    # ── helpers ───────────────────────────────────────────────────────────────────────────
    def m(self, label):
        return apps.get_model(f"omni_{label}")

    def o(self, label, /, **kw):
        model = self.m(label)
        if any(f.name == "created_by" for f in model._meta.concrete_fields):
            kw.setdefault("created_by", self.u)
        return model.objects.create(entity=self.e, **kw)

    def has(self, label):
        return self.m(label).objects.filter(entity=self.e).exists()

    def c(self, name):
        return _contact(self.e, name)

    def p(self, code, name, price, cost="0", qty=0, kind="product"):
        from modules.products.models import Product, UnitOfMeasure
        from modules.stock import services as stock

        p = Product.objects.filter(entity=self.e, code=code).first()
        if p is None:
            unit, _c = UnitOfMeasure.objects.get_or_create(
                entity=self.e, code="u", defaults={"labels": {"fr": "Unité"}}
            )
            p = Product.objects.create(
                entity=self.e,
                code=code,
                name=name,
                unit=unit,
                kind=kind,
                sale_price=D(price),
                purchase_price=D(cost),
                currency="XAF",
            )
            if qty:
                stock.move(entity=self.e, product=p, quantity=qty, kind="receipt")
        return p

    def d(self, days=0):
        return self.today + dt.timedelta(days=days)

    def t(self, days=0, hour=9, minute=0):
        return timezone.make_aware(dt.datetime.combine(self.d(days), dt.time(hour, minute)))

    def wh(self, code, name):
        from modules.stock.models import Warehouse

        return Warehouse.objects.get_or_create(entity=self.e, code=code, defaults={"name": name})[0]

    # ── 18 Achats ─────────────────────────────────────────────────────────────────────────
    def purchases(self):
        if self.has("purchases.PurchaseOrder"):
            return False
        sup = [self.c("Socaprod SA"), self.c("Ets Fotso & Fils"), self.c("Camlait Distribution")]
        rice = self.p("ACH-RIZ", "Riz parfumé (sac 25 kg)", "18500", "15000")
        oil = self.p("ACH-HUILE", "Huile raffinée (bidon 20 L)", "24000", "19500")
        sugar = self.p("ACH-SUCRE", "Sucre en morceaux (carton)", "16000", "13000")
        for s, prod, price, lead in (
            (sup[0], rice, "15000", 5),
            (sup[1], oil, "19500", 3),
            (sup[2], sugar, "13000", 7),
        ):
            self.o("purchases.SupplierPrice", supplier=s, product=prod, price=D(price), lead_days=lead)
        rows = [
            ("BC-2026-0001", sup[0], "received", -20, [(rice, 40, "15000", 40)]),
            ("BC-2026-0002", sup[1], "partial", -6, [(oil, 30, "19500", 18)]),
            ("BC-2026-0003", sup[2], "confirmed", -2, [(sugar, 50, "13000", 0)]),
            ("BC-2026-0004", sup[0], "draft", 0, [(rice, 20, "15000", 0), (sugar, 10, "13000", 0)]),
        ]
        for num, s, state, day, lines in rows:
            total = sum(D(q) * D(pr) for _p, q, pr, _r in lines)
            po = self.o(
                "purchases.PurchaseOrder",
                number=num,
                supplier=s,
                state=state,
                date=self.d(day),
                expected_date=self.d(day + 7),
                currency="XAF",
                total=total,
            )
            for prod, q, pr, rec in lines:
                self.o(
                    "purchases.PurchaseLine",
                    order=po,
                    product=prod,
                    label=prod.name,
                    quantity=D(q),
                    unit_price=D(pr),
                    received=D(rec),
                )

    # ── 11 Rendez-vous ────────────────────────────────────────────────────────────────────
    def appointments(self):
        if self.has("appointments.Provider"):
            return False
        consult = self.o(
            "appointments.BookableService", name="Consultation conseil", duration_minutes=45, price=D("15000")
        )
        visit = self.o(
            "appointments.BookableService", name="Visite technique à domicile", duration_minutes=90, price=D("25000")
        )
        pros = [self.o("appointments.Provider", name=n) for n in ("Mireille Ngo Bassa", "Serge Atangana")]
        for pro in pros:
            for wd in range(5):
                self.o("appointments.Availability", provider=pro, weekday=wd, start=dt.time(8), end=dt.time(17))
        rows = [
            ("Jean Mbarga", consult, 0, -3, 9, "done"),
            ("Awa Bello", visit, 1, -1, 14, "no_show"),
            ("Paul Essomba", consult, 0, 0, 10, "confirmed"),
            ("Clarisse Fouda", visit, 1, 1, 11, "booked"),
            ("Hervé Tchinda", consult, 0, 2, 15, "booked"),
            ("Nadège Abena", consult, 1, 3, 9, "cancelled"),
        ]
        for who, svc, pi, day, hour, state in rows:
            start = self.t(day, hour)
            self.o(
                "appointments.Appointment",
                contact=self.c(who),
                service=svc,
                provider=pros[pi],
                start=start,
                end=start + dt.timedelta(minutes=svc.duration_minutes),
                state=state,
                cancel_reason="Empêchement du client" if state == "cancelled" else "",
            )

    # ── 75 Abonnements ────────────────────────────────────────────────────────────────────
    def subscriptions(self):
        if self.has("subscriptions.Plan"):
            return False
        plans = [
            self.o(
                "subscriptions.Plan", code="mensuel", name="Mensuel", price=D("15000"), period_months=1, trial_days=7
            ),
            self.o("subscriptions.Plan", code="trimestriel", name="Trimestriel", price=D("40000"), period_months=3),
            self.o("subscriptions.Plan", code="annuel", name="Annuel", price=D("150000"), period_months=12),
        ]
        rows = [
            ("Jean Mbarga", 0, -40, "active"),
            ("Awa Bello", 1, -70, "active"),
            ("Paul Essomba", 2, -200, "active"),
            ("Clarisse Fouda", 0, -3, "trial"),
            ("Hervé Tchinda", 1, -120, "suspended"),
            ("Nadège Abena", 0, -90, "cancelled"),
        ]
        for who, pi, start, state in rows:
            plan = plans[pi]
            self.o(
                "subscriptions.Subscription",
                contact=self.c(who),
                plan=plan,
                start_date=self.d(start),
                current_period_end=self.d(start + 30 * plan.period_months if state != "trial" else start + 7),
                state=state,
                cancelled_on=self.d(-10) if state == "cancelled" else None,
                cancel_reason="Déménagement" if state == "cancelled" else "",
            )

    # ── 76 Adhésions ──────────────────────────────────────────────────────────────────────
    def memberships(self):
        if self.has("memberships.MembershipCategory"):
            return False
        cats = [
            self.o(
                "memberships.MembershipCategory",
                code="adulte",
                name="Adulte",
                dues_amount=D("25000"),
                period_months=12,
                min_age=18,
            ),
            self.o(
                "memberships.MembershipCategory",
                code="jeune",
                name="Jeune (12-17 ans)",
                dues_amount=D("10000"),
                period_months=12,
                min_age=12,
                max_age=17,
            ),
        ]
        rows = [
            ("Jean Mbarga", 0, "M-0001", "active", 200),
            ("Awa Bello", 0, "M-0002", "active", 120),
            ("Kevin Ndongo", 1, "M-0003", "active", 300),
            ("Paul Essomba", 0, "M-0004", "lapsed", -20),
            ("Grâce Mvondo", 1, "M-0005", "pending", None),
            ("Hervé Tchinda", 0, "M-0006", "active", 30),
        ]
        for who, ci, num, state, until in rows:
            born = self.d(-365 * (15 if ci else 34))
            mem = self.o(
                "memberships.Member",
                contact=self.c(who),
                category=cats[ci],
                number=num,
                birth_date=born,
                joined_on=self.d(-400),
                paid_until=self.d(until) if until is not None else None,
                state=state,
            )
            if until is not None:
                self.o(
                    "memberships.Dues",
                    member=mem,
                    period_start=self.d(until - 365),
                    period_end=self.d(until),
                    amount=cats[ci].dues_amount,
                    paid_on=self.d(until - 365),
                    method="mobile_money",
                )

    # ── 44 Boutique ───────────────────────────────────────────────────────────────────────
    def shop(self):
        if self.has("shop.Promotion"):
            return False
        self.o("shop.Attribute", name="Taille", values=["S", "M", "L", "XL"])
        self.o("shop.Attribute", name="Couleur", values=["Noir", "Blanc", "Bleu", "Rouge"])
        for code, name, price in (
            ("BTQ-POLO", "Polo coton", "8500"),
            ("BTQ-JEAN", "Jean slim", "15000"),
            ("BTQ-PAGNE", "Pagne wax 6 yards", "12000"),
        ):
            self.p(code, name, price, str(int(price) * 6 // 10), 25)
        self.o(
            "shop.Promotion",
            name="Soldes de fin d'année",
            percent=D("20"),
            start_date=self.d(-5),
            end_date=self.d(10),
            min_quantity=1,
        )
        self.o(
            "shop.Promotion",
            name="3 articles achetés : -10 %",
            percent=D("10"),
            start_date=self.d(-30),
            end_date=self.d(60),
            min_quantity=3,
        )
        self.o(
            "shop.Promotion",
            name="Rentrée scolaire",
            percent=D("15"),
            start_date=self.d(-120),
            end_date=self.d(-90),
            is_active=False,
        )
        for who, pts in (("Jean Mbarga", 320), ("Awa Bello", 1450), ("Clarisse Fouda", 80)):
            self.o("shop.LoyaltyAccount", customer=self.c(who), points=pts)

    # ── 45 Restaurant ─────────────────────────────────────────────────────────────────────
    def restaurant(self):
        if self.has("restaurant.Floor"):
            return False
        room, terrace = self.o("restaurant.Floor", name="Salle"), self.o("restaurant.Floor", name="Terrasse")
        tables = [
            self.o("restaurant.Table", floor=room if i < 4 else terrace, name=f"T{i + 1}", seats=4 if i % 2 else 2)
            for i in range(7)
        ]
        hot, bar = (
            self.o("restaurant.KitchenStation", name="Cuisine chaude"),
            self.o("restaurant.KitchenStation", name="Bar"),
        )
        fish = self.p("RST-POISSON", "Poisson frais (kg)", "0", "3000", 20)
        plantain = self.p("RST-PLANTAIN", "Plantain (régime)", "0", "2500", 10)
        menu = {}
        for code, name, price, course, station, recipe in (
            ("RST-NDOLE", "Ndolè crevettes", "4500", "main", hot, [(plantain, "0.2")]),
            ("RST-BRAISE", "Poisson braisé", "5000", "main", hot, [(fish, "0.5"), (plantain, "0.1")]),
            ("RST-SALADE", "Salade d'avocat", "2000", "starter", hot, []),
            ("RST-BEIGNET", "Beignets haricots", "1500", "starter", hot, []),
            ("RST-JUS", "Jus de foléré", "1000", "drink", bar, []),
            ("RST-ANANAS", "Ananas rôti", "1500", "dessert", hot, []),
        ):
            item = self.o(
                "restaurant.MenuItem", product=self.p(code, name, price, kind="service"), course=course, station=station
            )
            for ing, q in recipe:
                self.o("restaurant.RecipeLine", item=item, ingredient=ing, quantity=D(q))
            menu[code] = (item, D(price))
        orders = [
            (tables[0], 2, "open", [("RST-NDOLE", 1, "served"), ("RST-BRAISE", 1, "ready"), ("RST-JUS", 2, "served")]),
            (tables[2], 4, "open", [("RST-SALADE", 2, "sent"), ("RST-BRAISE", 2, "new")]),
            (tables[4], 2, "paid", [("RST-BRAISE", 2, "served"), ("RST-ANANAS", 2, "served")]),
            (None, 1, "paid", [("RST-NDOLE", 1, "served")]),
        ]
        for table, covers, state, lines in orders:
            order = self.o(
                "restaurant.RestaurantOrder",
                table=table,
                covers=covers,
                takeaway=table is None,
                waiter="Rodrigue",
                state=state,
                opened_at=self.t(0, 12, 15),
            )
            for code, q, kst in lines:
                item, price = menu[code]
                self.o(
                    "restaurant.OrderLine",
                    order=order,
                    item=item,
                    quantity=D(q),
                    unit_price=price,
                    kitchen_state=kst,
                    sent_at=self.t(0, 12, 20) if kst != "new" else None,
                )
            if table is not None and state == "open":
                type(table).objects.filter(pk=table.pk).update(state="occupied")
        type(tables[5]).objects.filter(pk=tables[5].pk).update(state="reserved")

    # ── 47 Boulangerie ────────────────────────────────────────────────────────────────────
    def bakery(self):
        if self.has("bakery.Recipe"):
            return False
        flour = self.p("BLG-FARINE", "Farine de blé (kg)", "0", "650", 500)
        yeast = self.p("BLG-LEVURE", "Levure boulangère (kg)", "0", "4000", 10)
        sugar = self.p("BLG-SUCRE", "Sucre (kg)", "0", "900", 50)
        recipes = []
        for code, name, price, yield_, life, ings in (
            ("BLG-BAGUETTE", "Baguette", "150", "100", 1, [(flour, "25"), (yeast, "0.5")]),
            ("BLG-PAINCHOC", "Pain au chocolat", "300", "60", 2, [(flour, "6"), (sugar, "1.5"), (yeast, "0.2")]),
            ("BLG-GATEAU", "Gâteau marbré", "3500", "10", 4, [(flour, "3"), (sugar, "2")]),
        ):
            r = self.o(
                "bakery.Recipe",
                product=self.p(code, name, price),
                name=name,
                batch_yield=D(yield_),
                shelf_life_days=life,
            )
            for ing, q in ings:
                self.o("bakery.RecipeIngredient", recipe=r, product=ing, quantity=D(q))
            recipes.append(r)
        for r, day, batches, state in (
            (recipes[0], -1, 3, "done"),
            (recipes[1], -1, 1, "done"),
            (recipes[0], 0, 4, "done"),
            (recipes[2], 0, 2, "planned"),
            (recipes[0], 1, 4, "planned"),
        ):
            self.o(
                "bakery.ProductionOrder",
                recipe=r,
                date=self.d(day),
                batches=D(batches),
                produced_quantity=r.batch_yield * batches if state == "done" else D(0),
                state=state,
            )
        self.o("bakery.LossRecord", product=recipes[0].product, date=self.d(-1), quantity=D(18), reason="unsold")
        self.o("bakery.LossRecord", product=recipes[1].product, date=self.d(-1), quantity=D(4), reason="burnt")

    # ── 55 Station-service ────────────────────────────────────────────────────────────────
    def fuel_station(self):
        if self.has("fuel_station.Tank"):
            return False
        sup = self.c("Tradex SA")
        tanks = []
        for code, name, price, cap, vol in (
            ("CUV-SP", "Super", "840", "30000", "12500"),
            ("CUV-GO", "Gasoil", "828", "40000", "6200"),
        ):
            prod = self.p(f"CARB-{code[-2:]}", f"{name} (litre)", price, str(int(price) - 60))
            tank = self.o(
                "fuel_station.Tank",
                code=code,
                product=prod,
                warehouse=self.wh(code, f"Cuve {name}"),
                capacity=D(cap),
                alert_level=D("8000"),
            )
            tanks.append((tank, D(price), D(vol)))
            self.o(
                "fuel_station.Delivery",
                tank=tank,
                supplier=sup,
                date=self.t(-3, 7),
                volume=D("15000"),
                unit_cost=D(price) - 60,
                delivery_note=f"BL-{code}-118",
            )
            self.o(
                "fuel_station.TankDip",
                tank=tank,
                measured_at=self.t(0, 6),
                measured_volume=D(vol),
                book_volume=D(vol) + 35,
                variance=D(-35),
            )
        pumps = [
            self.o("fuel_station.Pump", code=f"P{i + 1}", tank=tanks[i % 2][0], current_index=D(152000 + i * 9000))
            for i in range(4)
        ]
        for day, team, state, declared in (
            (-1, "Équipe B (nuit)", "closed", "1452000"),
            (0, "Équipe A (jour)", "open", None),
        ):
            due = D(0)
            shift = self.o(
                "fuel_station.Shift",
                team=team,
                attendant=self.c("Rodrigue Nkou" if day else "Bertrand Eto'o"),
                started_at=self.t(day, 6 if day == 0 else 18),
                state=state,
                ended_at=self.t(day + 1, 6) if state == "closed" else None,
            )
            for i, pump in enumerate(pumps):
                litres = D(380 + 90 * i) if state == "closed" else D(0)
                price = tanks[i % 2][1]
                opening = pump.current_index - (D(400) if day else D(0))
                self.o(
                    "fuel_station.PumpReading",
                    shift=shift,
                    pump=pump,
                    opening_index=opening,
                    closing_index=opening + litres if state == "closed" else None,
                    unit_price=price,
                    litres=litres,
                    amount=litres * price,
                )
                due += litres * price
            if state == "closed":
                type(shift).objects.filter(pk=shift.pk).update(
                    amount_due=due, cash_declared=D(declared), shortage=due - D(declared)
                )

    # ── 56 Quincaillerie ──────────────────────────────────────────────────────────────────
    def hardware_store(self):
        if self.has("hardware_store.SaleUnit"):
            return False
        cement = self.p("QNC-CIMENT", "Ciment CPJ 42,5 (sac 50 kg)", "5200", "4600", 200)
        iron = self.p("QNC-FER10", "Fer à béton Ø10 (barre 12 m)", "4800", "4100", 300)
        nails = self.p("QNC-POINTE", "Pointes 70 mm (kg)", "1500", "1100", 80)
        self.o("hardware_store.SaleUnit", product=cement, name="Palette de 40 sacs", factor=D(40), price=D("200000"))
        self.o("hardware_store.SaleUnit", product=iron, name="Botte de 10 barres", factor=D(10), price=D("46000"))
        self.o("hardware_store.SaleUnit", product=nails, name="Carton de 25 kg", factor=D(25), price=D("34000"))
        for prod, tiers in ((cement, [(50, "5000"), (200, "4900")]), (iron, [(100, "4650")])):
            for q, pr in tiers:
                self.o("hardware_store.PriceTier", product=prod, min_quantity=D(q), unit_price=D(pr))
        for who, limit, days, blocked in (
            ("BTP Ngoa SARL", "2000000", 30, False),
            ("Ets Kamga Construction", "800000", 15, False),
            ("Menuiserie Ondoa", "300000", 15, True),
        ):
            self.o("hardware_store.CreditAccount", customer=self.c(who), limit=D(limit), max_days=days, blocked=blocked)

    # ── 57 Grossiste ──────────────────────────────────────────────────────────────────────
    def wholesale(self):
        if self.has("wholesale.PriceList"):
            return False
        soda = self.p("GRS-SODA", "Boisson gazeuse 33 cl (casier 24)", "7200", "6000", 300)
        water = self.p("GRS-EAU", "Eau minérale 1,5 L (pack 6)", "2400", "1900", 400)
        detail = self.o("wholesale.PriceList", name="Détaillants", default_discount=D("5"))
        semi = self.o("wholesale.PriceList", name="Semi-grossistes", default_discount=D("10"))
        for pl, prod, pr, q in (
            (detail, soda, "6900", 5),
            (detail, water, "2300", 10),
            (semi, soda, "6600", 50),
            (semi, water, "2150", 100),
        ):
            self.o("wholesale.PriceListItem", price_list=pl, product=prod, price=D(pr), min_quantity=D(q))
        reps = [
            self.o(
                "wholesale.SalesRep",
                contact=self.c(n),
                commission_percent=D("3"),
                van=self.wh(f"VAN{i + 1}", f"Camionnette {n.split()[0]}"),
            )
            for i, n in enumerate(("Alain Biyong", "Martin Owona"))
        ]
        routes = [
            self.o("wholesale.Route", name=n, weekday=w)
            for n, w in (("Akwa – Bonapriso", 0), ("Bonabéri", 2), ("Deïdo – Bepanda", 4))
        ]
        for route, rep, day, state, sold, coll in (
            (routes[0], reps[0], -7, "closed", "1250000", "1180000"),
            (routes[1], reps[1], -5, "closed", "860000", "860000"),
            (routes[2], reps[0], 0, "loaded", "0", "0"),
            (routes[0], reps[0], 7, "planned", "0", "0"),
        ):
            self.o(
                "wholesale.Tour",
                route=route,
                rep=rep,
                date=self.d(day),
                state=state,
                sold_amount=D(sold),
                collected=D(coll),
                loaded={"GRS-SODA": 60, "GRS-EAU": 80} if state != "planned" else {},
            )

    # ── 59 Concessionnaire ────────────────────────────────────────────────────────────────
    def car_dealer(self):
        if self.has("car_dealer.Vehicle"):
            return False
        cars = []
        for vin, make, model, year, km, cond, colour, cost, price, state in (
            ("JTDBR32E720123456", "Toyota", "Corolla", 2026, 0, "new", "Blanc", "14500000", "17900000", "in_stock"),
            ("KMHJ381ABHU654321", "Hyundai", "Tucson", 2026, 0, "new", "Gris", "19000000", "23500000", "reserved"),
            ("JN1TANT31U0098765", "Nissan", "X-Trail", 2021, 68000, "used", "Noir", "9800000", "12500000", "in_stock"),
            ("MA3FC31S000445566", "Suzuki", "Swift", 2023, 21000, "used", "Rouge", "5200000", "6900000", "sold"),
            ("WVWZZZ6RZEY112233", "Volkswagen", "Polo", 2020, 84000, "used", "Bleu", "4300000", "5600000", "in_stock"),
        ):
            cars.append(
                self.o(
                    "car_dealer.Vehicle",
                    vin=vin,
                    make=make,
                    model=model,
                    year=year,
                    mileage=km,
                    condition=cond,
                    colour=colour,
                    purchase_cost=D(cost),
                    list_price=D(price),
                    state=state,
                )
            )
        self.o(
            "car_dealer.TestDrive",
            vehicle=cars[0],
            customer=self.c("Paul Essomba"),
            start=self.t(1, 10),
            end=self.t(1, 11),
            licence_number="CE-2014-55871",
            state="booked",
        )
        self.o(
            "car_dealer.TestDrive",
            vehicle=cars[1],
            customer=self.c("Awa Bello"),
            start=self.t(-4, 15),
            end=self.t(-4, 16),
            licence_number="LT-2011-31877",
            state="done",
            feedback="Très satisfaite, réserve le véhicule.",
        )
        trade = self.o(
            "car_dealer.TradeIn",
            customer=self.c("Awa Bello"),
            vin="JTMBF4DV0A5012345",
            make="Toyota",
            model="RAV4",
            year=2015,
            mileage=142000,
            valuation=D("4200000"),
            state="accepted",
        )
        self.o(
            "car_dealer.VehicleSale",
            vehicle=cars[1],
            customer=self.c("Awa Bello"),
            price=D("23500000"),
            trade_in=trade,
            down_payment=D("5000000"),
            lender="Afriland First Bank",
            months=36,
            annual_rate=D("9.5"),
            monthly_payment=D("459000"),
            state="reserved",
        )
        self.o(
            "car_dealer.VehicleSale",
            vehicle=cars[3],
            customer=self.c("Jean Mbarga"),
            price=D("6700000"),
            down_payment=D("6700000"),
            state="delivered",
        )

    # ── 94 Traiteur ───────────────────────────────────────────────────────────────────────
    def catering(self):
        if self.has("catering.Equipment"):
            return False
        eq = [
            self.o("catering.Equipment", name=n, quantity_owned=q, rental_price=D(r), replacement_price=D(rp))
            for n, q, r, rp in (
                ("Chaise Napoléon", 300, "500", "15000"),
                ("Table ronde 10 pers.", 30, "3000", "60000"),
                ("Chauffe-plat inox", 20, "5000", "45000"),
            )
        ]
        menu = [
            self.p("TRT-BUFFET", "Buffet camerounais (par pers.)", "8500", kind="service"),
            self.p("TRT-COCKTAIL", "Cocktail dînatoire (par pers.)", "6000", kind="service"),
            self.p("TRT-BOISSON", "Forfait boissons (par pers.)", "2500", kind="service"),
        ]
        for client, name, day, addr, guests, state, lines, eqs in (
            (
                "Famille Ngono",
                "Mariage Ngono – Ateba",
                12,
                "Salle des fêtes, Bastos, Yaoundé",
                250,
                "accepted",
                [(0, "8500"), (2, "2500")],
                [(0, 250), (1, 25), (2, 12)],
            ),
            (
                "MTN Cameroun",
                "Séminaire annuel des ventes",
                25,
                "Hôtel Sawa, Douala",
                120,
                "draft",
                [(1, "6000"), (2, "2500")],
                [(2, 6)],
            ),
            (
                "Lycée de Biyem-Assi",
                "Fête de fin d'année",
                -10,
                "Lycée de Biyem-Assi",
                180,
                "closed",
                [(0, "8000")],
                [(0, 180), (1, 18)],
            ),
        ):
            total = sum(D(pr) * guests for _i, pr in lines)
            q = self.o(
                "catering.EventQuote",
                customer=self.c(client),
                event_name=name,
                event_date=self.d(day),
                address=addr,
                guests=guests,
                state=state,
                deposit_percent=D("40"),
                total=total,
            )
            for i, pr in lines:
                self.o("catering.QuoteMenuLine", quote=q, product=menu[i], per_guest=D(1), unit_price=D(pr))
            for i, n in eqs:
                self.o(
                    "catering.EquipmentBooking",
                    quote=q,
                    equipment=eq[i],
                    quantity=n,
                    returned=n if state == "closed" else 0,
                )

    # ── 46 Hôtel ──────────────────────────────────────────────────────────────────────────
    def hotel(self):
        if self.has("hotel.RoomType"):
            return False
        std = self.o("hotel.RoomType", code="standard", name="Chambre standard", capacity=2, nightly_rate=D("35000"))
        sup = self.o(
            "hotel.RoomType", code="superieure", name="Chambre supérieure", capacity=2, nightly_rate=D("55000")
        )
        ste = self.o("hotel.RoomType", code="suite", name="Suite junior", capacity=3, nightly_rate=D("95000"))
        rooms = {}
        for num, rt, floor, hk in (
            ("101", std, "1", "clean"),
            ("102", std, "1", "dirty"),
            ("103", std, "1", "clean"),
            ("201", sup, "2", "clean"),
            ("202", sup, "2", "maintenance"),
            ("301", ste, "3", "clean"),
        ):
            rooms[num] = self.o("hotel.Room", number=num, room_type=rt, floor=floor, housekeeping=hk)
        for num, guest, rt, room, arr, nights, state, channel in (
            ("RSV-2026-0001", "Jean Mbarga", std, "101", -2, 4, "checked_in", "direct"),
            ("RSV-2026-0002", "Société Alucam", sup, "201", -1, 3, "checked_in", "company"),
            ("RSV-2026-0003", "Awa Bello", std, "102", -4, 4, "checked_out", "ota"),
            ("RSV-2026-0004", "Paul Essomba", ste, None, 2, 2, "confirmed", "phone"),
            ("RSV-2026-0005", "Clarisse Fouda", sup, None, 5, 3, "confirmed", "ota"),
            ("RSV-2026-0006", "Hervé Tchinda", std, None, -3, 1, "no_show", "direct"),
        ):
            res = self.o(
                "hotel.Reservation",
                number=num,
                guest=self.c(guest),
                room_type=rt,
                room=rooms[room] if room else None,
                arrival=self.d(arr),
                departure=self.d(arr + nights),
                adults=2,
                rate=rt.nightly_rate,
                channel=channel,
                state=state,
            )
            if state in ("checked_in", "checked_out"):
                for n in range(min(nights, -arr)):
                    self.o(
                        "hotel.FolioCharge",
                        reservation=res,
                        date=self.d(arr + n),
                        label="Nuitée",
                        amount=rt.nightly_rate,
                    )
                self.o("hotel.FolioCharge", reservation=res, date=self.d(arr), label="Restaurant", amount=D("12500"))
            if state == "checked_in":
                type(rooms[room]).objects.filter(pk=rooms[room].pk).update(occupied=True)
        for num, kind, done in (
            ("102", "departure", False),
            ("101", "stayover", True),
            ("201", "stayover", False),
            ("202", "maintenance", False),
        ):
            self.o("hotel.HousekeepingTask", room=rooms[num], date=self.today, kind=kind, done=done)

    # ── 48 Salon de beauté ────────────────────────────────────────────────────────────────
    def beauty_salon(self):
        if self.has("beauty_salon.Treatment"):
            return False
        svc_model, prov_model = self.m("appointments.BookableService"), self.m("appointments.Provider")
        treatments = []
        for name, minutes, price, cat in (
            ("Tresses africaines", 180, "15000", "hair"),
            ("Manucure gel", 60, "8000", "nails"),
            ("Soin du visage", 45, "12000", "face"),
            ("Défrisage + brushing", 90, "10000", "hair"),
        ):
            prod = self.p(f"BTE-{cat.upper()}-{minutes}", name, price, kind="service")
            svc = svc_model.objects.create(
                entity=self.e, name=name, duration_minutes=minutes, price=D(price), product=prod
            )
            treatments.append(self.o("beauty_salon.Treatment", service=svc, product=prod, category=cat))
        stylists = []
        for name in ("Linda Mefire", "Sandrine Ebodé"):
            pro = prov_model.objects.create(entity=self.e, name=name)
            stylists.append(self.o("beauty_salon.Stylist", provider=pro, commission_percent=D("30")))
        pack = self.o(
            "beauty_salon.Package",
            name="Forfait 5 soins du visage",
            treatment=treatments[2],
            sessions=5,
            price=D("50000"),
            validity_days=180,
        )
        bal = self.o(
            "beauty_salon.PackageBalance",
            customer=self.c("Clarisse Fouda"),
            package=pack,
            remaining=3,
            expires_on=self.d(120),
        )
        appt = self.m("appointments.Appointment")
        for who, ti, si, day, hour, state, paid in (
            ("Awa Bello", 0, 0, -2, 9, "done", None),
            ("Clarisse Fouda", 2, 1, -1, 14, "done", bal),
            ("Nadège Abena", 1, 1, 0, 11, "confirmed", None),
            ("Grâce Mvondo", 3, 0, 1, 10, "booked", None),
        ):
            tr, st = treatments[ti], stylists[si]
            a = appt.objects.create(
                entity=self.e,
                contact=self.c(who),
                service=tr.service,
                provider=st.provider,
                start=self.t(day, hour),
                end=self.t(day, hour) + dt.timedelta(minutes=tr.service.duration_minutes),
                state=state,
            )
            if state == "done":
                amount = D(0) if paid else tr.service.price
                self.o(
                    "beauty_salon.Visit",
                    appointment=a,
                    stylist=st,
                    amount=amount,
                    paid_with_package=paid,
                    commission=(tr.service.price * st.commission_percent / 100).quantize(D("1")),
                    date=self.d(day),
                )

    # ── 58 Salle de sport ─────────────────────────────────────────────────────────────────
    def gym(self):
        if self.has("gym.Coach"):
            return False
        members = ["Jean Mbarga", "Awa Bello", "Kevin Ndongo", "Paul Essomba", "Grâce Mvondo"]
        for i, who in enumerate(members):
            self.o("gym.AccessCard", contact=self.c(who), code=f"GYM-{1001 + i}", is_active=i != 3)
        for i, who in enumerate(members):
            ok = i != 3
            self.o(
                "gym.AccessLog",
                card_code=f"GYM-{1001 + i}",
                contact=self.c(who),
                at=self.t(0, 6 + i),
                granted=ok,
                reason="" if ok else "Abonnement suspendu",
            )
        coaches = [
            self.o("gym.Coach", contact=self.c(n), specialties=s)
            for n, s in (("Rodrigue Nkou", "Musculation, cross-training"), ("Mireille Ngo Bassa", "Zumba, yoga"))
        ]
        for name, ci, day, hour, cap, room in (
            ("Zumba", 1, 0, 18, 20, "Studio"),
            ("Cross-training", 0, 0, 19, 12, "Plateau"),
            ("Yoga", 1, 1, 7, 15, "Studio"),
            ("Circuit training", 0, 2, 18, 12, "Plateau"),
        ):
            cls = self.o(
                "gym.GymClass",
                name=name,
                coach=coaches[ci],
                start=self.t(day, hour),
                duration_minutes=60,
                capacity=cap,
                room=room,
            )
            for who in members[: 3 + ci]:
                self.o("gym.ClassBooking", gym_class=cls, contact=self.c(who), state="booked")

    # ── 59 Événementiel ───────────────────────────────────────────────────────────────────
    def events(self):
        if self.has("events.Event"):
            return False
        ev = [
            self.o(
                "events.Event",
                name=n,
                venue=v,
                start=self.t(d, h),
                end=self.t(d, h) + dt.timedelta(hours=5),
                capacity=c,
                state=s,
                organiser=self.c("Ets Africa Events"),
                budget=D(b),
            )
            for n, v, d, h, c, s, b in (
                (
                    "Festival Ngondo – soirée de gala",
                    "Palais des sports de Douala",
                    14,
                    18,
                    800,
                    "published",
                    "12000000",
                ),
                ("Salon de l'entrepreneuriat", "Palais des Congrès, Yaoundé", 30, 9, 1500, "draft", "25000000"),
                ("Concert de fin d'année", "Esplanade de Bonanjo", -8, 19, 2000, "closed", "18000000"),
            )
        ]
        for e, types in (
            (ev[0], [("Standard", "10000", 600, 214), ("VIP", "35000", 200, 58)]),
            (ev[2], [("Pelouse", "5000", 1800, 1650)]),
        ):
            for name, price, quota, sold in types:
                tt = self.o(
                    "events.TicketType",
                    event=e,
                    name=name,
                    price=D(price),
                    quota=quota,
                    sale_start=self.t(-30),
                    sale_end=e.start,
                )
                for k in range(min(sold, 6)):
                    used = e.state == "closed"
                    self.o(
                        "events.Ticket",
                        ticket_type=tt,
                        code=f"{e.pk}-{tt.pk}-{k + 1:04d}",
                        state="used" if used else "valid",
                        checked_in_at=e.start if used else None,
                    )
        for vendor, service, cost, ok in (
            ("Sono Plus", "Sonorisation et lumières", "1800000", True),
            ("Sécurité Gardiennage du Littoral", "Sécurité (20 agents)", "900000", True),
            ("Ets Fotso & Fils", "Buvettes", "0", False),
        ):
            self.o(
                "events.EventVendor", event=ev[0], vendor=self.c(vendor), service=service, cost=D(cost), confirmed=ok
            )
        tent = self.o("events.RentalItem", name="Bâche 10 × 20 m", quantity_owned=6, price_per_day=D("75000"))
        chairs = self.o("events.RentalItem", name="Chaise plastique", quantity_owned=500, price_per_day=D("150"))
        self.o(
            "events.Rental",
            item=tent,
            customer=self.c("Famille Ngono"),
            quantity=2,
            start_date=self.d(11),
            end_date=self.d(13),
            state="booked",
        )
        self.o(
            "events.Rental",
            item=chairs,
            customer=self.c("Paroisse Saint-Michel"),
            quantity=200,
            start_date=self.d(-2),
            end_date=self.d(1),
            state="out",
        )

    # ── 60 Agence de voyages ──────────────────────────────────────────────────────────────
    def travel_agency(self):
        if self.has("travel_agency.TravelPackage"):
            return False
        dubai = self.o(
            "travel_agency.TravelPackage",
            name="Dubaï shopping 6 nuits",
            destination="Dubaï",
            nights=6,
            price_per_person=D("1150000"),
            components=["vol A/R", "hôtel 4*", "transferts", "visa"],
        )
        kribi = self.o(
            "travel_agency.TravelPackage",
            name="Week-end à Kribi",
            destination="Kribi",
            nights=2,
            price_per_person=D("120000"),
            components=["transport", "hôtel bord de mer", "excursion chutes de la Lobé"],
        )
        airline, hotel = self.c("Air Côte d'Ivoire (agence Douala)"), self.c("Hôtel Ilomba, Kribi")
        for num, who, dest, dep, ret, pkg, state, books in (
            (
                "DOS-2026-0001",
                "Jean Mbarga",
                "Dubaï",
                20,
                26,
                dubai,
                "confirmed",
                [
                    ("flight", "Vol DLA–ABJ–DXB A/R", airline, "780000", "850000"),
                    ("visa", "Visa touristique 30 jours", None, "95000", "120000"),
                ],
            ),
            (
                "DOS-2026-0002",
                "Awa Bello",
                "Kribi",
                3,
                5,
                kribi,
                "confirmed",
                [("hotel", "Chambre double, 2 nuits", hotel, "90000", "110000")],
            ),
            (
                "DOS-2026-0003",
                "Paul Essomba",
                "Paris",
                45,
                60,
                None,
                "quote",
                [("flight", "Vol DLA–CDG A/R", airline, "650000", "720000")],
            ),
            (
                "DOS-2026-0004",
                "Clarisse Fouda",
                "Kribi",
                -20,
                -18,
                kribi,
                "travelled",
                [("transfer", "Transport Douala–Kribi A/R", None, "20000", "30000")],
            ),
        ):
            f = self.o(
                "travel_agency.TravelFile",
                number=num,
                customer=self.c(who),
                destination=dest,
                departure_date=self.d(dep),
                return_date=self.d(ret),
                package=pkg,
                state=state,
            )
            for kind, label, sup, cost, price in books:
                self.o(
                    "travel_agency.TravelBooking",
                    file=f,
                    kind=kind,
                    label=label,
                    supplier=sup,
                    start_date=self.d(dep),
                    cost=D(cost),
                    price=D(price),
                    reference=f"{num[-4:]}-{kind[:3].upper()}",
                )

    # ── 61 Club sportif ───────────────────────────────────────────────────────────────────
    def sports_club(self):
        if self.has("sports_club.Season"):
            return False
        season = self.o("sports_club.Season", name="Saison 2026-2027", start_date=self.d(-100), end_date=self.d(200))
        u15 = self.o("sports_club.AgeCategory", code="u15", name="Moins de 15 ans", min_age=13, max_age=14)
        sen = self.o("sports_club.AgeCategory", code="seniors", name="Seniors", min_age=18)
        member_model = self.m("memberships.Member")
        for i, mem in enumerate(member_model.objects.filter(entity=self.e).order_by("pk")[:5]):
            cat = u15 if mem.category.code == "jeune" else sen
            self.o(
                "sports_club.Licence",
                member=mem,
                season=season,
                category=cat,
                number=f"LIC-26-{i + 1:04d}",
                medical_certificate_date=self.d(-60 + i * 30) if i != 2 else None,
            )
        ours = [
            self.o("sports_club.Team", name=n, season=season, category=c, coach=self.c("Rodrigue Nkou"))
            for n, c in (("Étoile de Bonamoussadi – Seniors", sen), ("Étoile de Bonamoussadi – U15", u15))
        ]
        others = [
            self.o("sports_club.Team", name=n, season=season, category=sen, external=True)
            for n in ("Union de Douala", "Caïman de Douala", "Dynamo de Douala")
        ]
        comp = self.o("sports_club.Competition", name="Championnat régional du Littoral", season=season)
        for home, away, day, hs, aws, state in (
            (ours[0], others[0], -14, 2, 1, "played"),
            (others[1], ours[0], -7, 0, 0, "played"),
            (ours[0], others[2], 6, None, None, "scheduled"),
        ):
            self.o(
                "sports_club.Match",
                competition=comp,
                home=home,
                away=away,
                kickoff=self.t(day, 15, 30),
                venue="Stade de la Réunification" if home == ours[0] else "",
                home_score=hs,
                away_score=aws,
                state=state,
            )

    # ── 62 Cinéma et spectacles ───────────────────────────────────────────────────────────
    def cinema(self):
        if self.has("cinema.Hall"):
            return False
        h1 = self.o(
            "cinema.Hall",
            name="Salle 1",
            rows=12,
            seats_per_row=16,
            disabled_seats=["A1", "A2"],
            premium_rows=["H", "I"],
        )
        h2 = self.o("cinema.Hall", name="Salle 2", rows=8, seats_per_row=12, disabled_seats=[], premium_rows=[])
        shows = [
            self.o("cinema.Show", title=t, kind=k, duration_minutes=m, rating=r)
            for t, k, m, r in (
                ("Les Saisons du fleuve", "film", 112, "Tous publics"),
                ("Nuit des humoristes", "play", 120, "-12 ans"),
                ("Le Dernier Pêcheur de Limbé", "film", 98, "Tous publics"),
            )
        ]
        for show, hall, day, hour, price, lang, sold in (
            (shows[0], h1, 0, 18, "3500", "VF", 9),
            (shows[0], h1, 0, 21, "3500", "VF", 4),
            (shows[1], h2, 1, 20, "7000", "Français", 6),
            (shows[2], h2, 2, 16, "3000", "VOSTFR", 0),
        ):
            start = self.t(day, hour)
            sc = self.o(
                "cinema.Screening",
                show=show,
                hall=hall,
                start=start,
                end=start + dt.timedelta(minutes=show.duration_minutes + 15),
                price=D(price),
                premium_price=D(price) + 1500,
                language=lang,
            )
            for k in range(sold):
                self.o("cinema.SeatTicket", screening=sc, seat=f"{'DEFG'[k % 4]}{k + 3}", price=D(price), state="sold")

    # ── 63 Parc de loisirs ────────────────────────────────────────────────────────────────
    def leisure_park(self):
        if self.has("leisure_park.Attraction"):
            return False
        day_pass = self.o(
            "leisure_park.ParkTicketType",
            name="Pass journée",
            product=self.p("PRC-JOUR", "Pass journée parc", "5000", kind="service"),
            entries=1,
        )
        kid = self.o(
            "leisure_park.ParkTicketType",
            name="Pass enfant",
            product=self.p("PRC-ENF", "Pass enfant parc", "3000", kind="service"),
            entries=1,
        )
        for k in range(8):
            tt = kid if k % 3 == 0 else day_pass
            self.o(
                "leisure_park.ParkTicket",
                ticket_type=tt,
                code=f"PRK-{self.today:%m%d}-{k + 1:03d}",
                valid_on=self.today,
                entries_used=1 if k < 6 else 0,
            )
        rides = [
            self.o("leisure_park.Attraction", name=n, capacity_per_cycle=c, cycle_minutes=m, min_height_cm=h, is_open=o)
            for n, c, m, h, o in (
                ("Grand huit", 24, 5, 130, True),
                ("Toboggans aquatiques", 10, 3, 110, True),
                ("Manège enfants", 16, 4, 0, True),
                ("Bateau pirate", 30, 6, 120, False),
            )
        ]
        for k in range(5):
            self.o(
                "leisure_park.QueueEntry",
                attraction=rides[k % 2],
                ticket_code=f"PRK-{self.today:%m%d}-{k + 1:03d}",
                party_size=2,
                slot=self.t(0, 14, 10 * k),
                state=("boarded", "boarded", "called", "waiting", "waiting")[k],
            )
        for k in range(6):
            self.o(
                "leisure_park.EntryLog",
                code=f"PRK-{self.today:%m%d}-{k + 1:03d}",
                at=self.t(0, 10, 5 * k),
                granted=True,
            )
        self.o(
            "leisure_park.EntryLog",
            code="PRK-1201-044",
            at=self.t(0, 10, 40),
            granted=False,
            reason="Billet d'une autre date",
        )

    # ── 113 Pressing ──────────────────────────────────────────────────────────────────────
    def laundry(self):
        if self.has("laundry.LaundryService"):
            return False
        svc = {
            k: self.o(
                "laundry.LaundryService",
                item_type=n,
                treatment=t,
                price=D(p),
                express_price=D(p) * 2 // 1 * D("0.75"),
                turnaround_hours=h,
            )
            for k, n, t, p, h in (
                ("shirt", "Chemise", "wash_iron", "800", 48),
                ("suit", "Costume 2 pièces", "dry_clean", "4500", 72),
                ("dress", "Robe en pagne", "wash_iron", "1500", 48),
                ("sheet", "Drap", "wash_iron", "1000", 48),
            )
        }
        for num, who, day, express, state, items in (
            ("DEP-2026-0001", "Jean Mbarga", -4, False, "picked_up", [("shirt", 5, "done"), ("suit", 1, "done")]),
            ("DEP-2026-0002", "Awa Bello", -2, False, "ready", [("dress", 3, "done"), ("sheet", 2, "done")]),
            ("DEP-2026-0003", "Paul Essomba", -1, True, "received", [("suit", 2, "ironing"), ("shirt", 3, "washing")]),
            ("DEP-2026-0004", "Grâce Mvondo", 0, False, "received", [("shirt", 4, "received")]),
            ("DEP-2026-0005", "Hervé Tchinda", -75, False, "abandoned", [("suit", 1, "done")]),
        ):
            total = sum(svc[k].price * n for k, n, _s in items)
            dep = self.o(
                "laundry.Deposit",
                number=num,
                customer=self.c(who),
                received_at=self.t(day, 9),
                promised_at=self.t(day + (1 if express else 2), 17),
                express=express,
                state=state,
                total=total,
                advance=total / 2 if state != "picked_up" else total,
            )
            n_tag = 1
            for k, n, stage in items:
                for _i in range(n):
                    it = self.o(
                        "laundry.DepositItem",
                        deposit=dep,
                        service=svc[k],
                        tag=f"{num[-4:]}-{n_tag:02d}",
                        description=svc[k].item_type,
                        price=svc[k].price,
                        stage=stage,
                        defects="Bouton manquant" if n_tag == 2 and k == "shirt" else "",
                    )
                    n_tag += 1
            if num == "DEP-2026-0001":
                self.o(
                    "laundry.Claim",
                    item=it,
                    description="Tache de rouille apparue après nettoyage.",
                    compensation=D("15000"),
                    state="open",
                )

    # ── 114 Pompes funèbres ───────────────────────────────────────────────────────────────
    def funeral(self):
        if self.has("funeral.CeremonyPlace"):
            return False
        chapel = self.o("funeral.CeremonyPlace", name="Salon funéraire principal", capacity=150)
        morgue = self.o("funeral.CeremonyPlace", name="Morgue – salle de levée", capacity=60)
        coffin = self.p("FUN-CERCUEIL", "Cercueil chêne capitonné", "650000", "420000", 6)
        corbillard = self.p("FUN-CORBILLARD", "Corbillard (journée)", "150000", kind="service")
        conserv = self.p("FUN-CONSERV", "Conservation à la morgue (jour)", "15000", kind="service")
        for num, name, death, family, state, svc, cer in (
            (
                "DEF-2026-0001",
                "Émile Nkoulou",
                -9,
                "Famille Nkoulou",
                "invoiced",
                [(coffin, 1, "650000"), (corbillard, 2, "150000"), (conserv, 8, "15000")],
                [
                    ("viewing", morgue, "", -1, 8),
                    ("religious", None, "Cathédrale Saints-Pierre-et-Paul, Douala", -1, 11),
                    ("burial", None, "Cimetière de Bonadibong", -1, 14),
                ],
            ),
            (
                "DEF-2026-0002",
                "Marthe Ekambi",
                -2,
                "Famille Ekambi",
                "open",
                [(conserv, 2, "15000")],
                [("viewing", chapel, "", 5, 9), ("transfer", None, "Village Mbanga", 5, 13)],
            ),
        ):
            f = self.o(
                "funeral.DeceasedFile",
                number=num,
                deceased_name=name,
                death_date=self.d(death),
                birth_date=self.d(death - 365 * 74),
                death_place="Hôpital Laquintinie, Douala",
                death_certificate_ref=f"AD-{abs(death)}-2026",
                family_contact=self.c(family),
                state=state,
            )
            for prod, q, pr in svc:
                self.o("funeral.FileService", file=f, product=prod, quantity=D(q), unit_price=D(pr))
            for kind, place, ext, day, hour in cer:
                self.o(
                    "funeral.Ceremony",
                    file=f,
                    kind=kind,
                    place=place,
                    external_place=ext,
                    start=self.t(day, hour),
                    end=self.t(day, hour + 2),
                    officiant="Abbé Jean-Marie Eyenga" if kind == "religious" else "",
                )

    # ── 115 Réparation (électronique, électroménager) ─────────────────────────────────────
    def repair_shop(self):
        if self.has("repair_shop.RepairTicket"):
            return False
        screen = self.p("REP-ECRAN", "Écran Samsung A54", "45000", "32000", 4)
        battery = self.p("REP-BATT", "Batterie iPhone 12", "25000", "15000", 6)
        rows = [
            (
                "REP-2026-0001",
                "Jean Mbarga",
                "phone",
                "Samsung",
                "Galaxy A54",
                "Écran fissuré",
                "repaired",
                screen,
                "10000",
            ),
            (
                "REP-2026-0002",
                "Awa Bello",
                "phone",
                "Apple",
                "iPhone 12",
                "Batterie se décharge vite",
                "approved",
                battery,
                "8000",
            ),
            (
                "REP-2026-0003",
                "Paul Essomba",
                "tv",
                "LG",
                "55UQ7500",
                "Pas d'image, son présent",
                "diagnosed",
                None,
                "15000",
            ),
            (
                "REP-2026-0004",
                "Clarisse Fouda",
                "appliance",
                "Midea",
                "Réfrigérateur 300 L",
                "Ne refroidit plus",
                "received",
                None,
                "0",
            ),
            ("REP-2026-0005", "Hervé Tchinda", "computer", "HP", "ProBook 450", "Clavier HS", "refused", None, "12000"),
        ]
        for i, (num, who, dev, brand, model, issue, state, part, labour) in enumerate(rows):
            t = self.o(
                "repair_shop.RepairTicket",
                number=num,
                customer=self.c(who),
                device_type=dev,
                brand=brand,
                model=model,
                reported_issue=issue,
                received_at=self.t(-6 + i, 10),
                state=state,
                labour=D(labour),
                diagnosis="" if state == "received" else "Diagnostic fait, devis remis au client.",
                accessories="Chargeur" if dev in ("phone", "computer") else "",
            )
            if part:
                self.o(
                    "repair_shop.PartLine",
                    ticket=t,
                    product=part,
                    quantity=D(1),
                    unit_price=part.sale_price,
                    consumed=state == "repaired",
                )

    # ── 48 Gestion locative ───────────────────────────────────────────────────────────────
    def property_rental(self):
        if self.has("property_rental.Property"):
            return False
        types = {}
        for code, name, res in (
            ("appartement", "Appartement", True),
            ("studio", "Studio", True),
            ("boutique", "Boutique", False),
            ("immeuble", "Immeuble", False),
        ):
            types[code] = self.m("property_rental.PropertyType").objects.filter(
                entity=self.e, code=code
            ).first() or self.o("property_rental.PropertyType", code=code, name=name, is_residential=res)
        owner = self.c("SCI Les Palmiers")
        bldg = self.o(
            "property_rental.Property",
            code="IMM-BONA",
            name="Résidence Les Palmiers",
            type=types["immeuble"],
            owner=owner,
            address="Rue Njo-Njo, Bonapriso",
            city="Douala",
            status="unavailable",
        )
        units = []
        for code, name, tp, surface, rooms, rent, charges, status in (
            ("A1", "Appartement A1", "appartement", "95", 3, "250000", "20000", "let"),
            ("A2", "Appartement A2", "appartement", "95", 3, "250000", "20000", "let"),
            ("S1", "Studio S1", "studio", "32", 1, "90000", "10000", "let"),
            ("S2", "Studio S2", "studio", "32", 1, "90000", "10000", "available"),
            ("B1", "Boutique rez-de-chaussée", "boutique", "60", 1, "180000", "15000", "let"),
        ):
            units.append(
                self.o(
                    "property_rental.Property",
                    code=f"IMM-BONA-{code}",
                    name=name,
                    type=types[tp],
                    parent=bldg,
                    owner=owner,
                    address="Rue Njo-Njo, Bonapriso",
                    city="Douala",
                    surface=D(surface),
                    rooms=rooms,
                    reference_rent=D(rent),
                    reference_charges=D(charges),
                    status=status,
                )
            )
        tenants = ["Jean Mbarga", "Awa Bello", "Kevin Ndongo", None, "Pharmacie du Rond-Point"]
        for i, (unit, who) in enumerate(zip(units, tenants, strict=True)):
            if who is None:
                continue
            lease = self.o(
                "property_rental.Lease",
                number=f"BAIL-2026-{i + 1:04d}",
                property=unit,
                tenant=self.c(who),
                start_date=self.d(-300 + i * 40),
                periodicity="monthly",
                payment_day=5,
                rent=unit.reference_rent,
                charges=unit.reference_charges,
                currency="XAF",
                deposit=unit.reference_rent * 2,
            )
            for k, status in enumerate(("paid", "paid", "partial" if i == 2 else "paid", "due")):
                start = (self.today.replace(day=1) - dt.timedelta(days=31 * (3 - k))).replace(day=1)
                end = (start + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1)
                total = lease.rent + lease.charges
                paid = total if status == "paid" else (total / 2 if status == "partial" else D(0))
                self.o(
                    "property_rental.RentCall",
                    lease=lease,
                    period_start=start,
                    period_end=end,
                    due_date=start.replace(day=5),
                    rent=lease.rent,
                    charges=lease.charges,
                    total=total,
                    amount_paid=paid,
                    status=status,
                    receipt_number=f"QT-{lease.number[-4:]}-{k + 1}" if status == "paid" else "",
                    reminders_sent=1 if status == "partial" else 0,
                )
            if i == 0:
                self.o(
                    "property_rental.Inspection",
                    lease=lease,
                    kind="entry",
                    date=lease.start_date,
                    keys=3,
                    rooms={"séjour": "bon état", "cuisine": "bon état", "chambres": "peinture à refaire (ch. 2)"},
                    meters={"eau": 1250, "électricité": 48210},
                    signed_by_tenant=True,
                )
        self.o(
            "property_rental.Incident",
            property=units[1],
            title="Fuite sous l'évier de la cuisine",
            charged_to="owner",
            cost=D("35000"),
            status="in_progress",
        )
        self.o(
            "property_rental.Incident",
            property=units[4],
            title="Rideau métallique bloqué",
            charged_to="tenant",
            cost=D("60000"),
            status="open",
        )

    # ── 100 Agence immobilière ────────────────────────────────────────────────────────────
    def real_estate_agency(self):
        if self.has("real_estate_agency.Mandate"):
            return False
        mandates = []
        for i, (owner, kind, excl, price, status, title, ptype, city, district, surface, rooms) in enumerate(
            (
                (
                    "Famille Douala Manga Bell",
                    "sale",
                    True,
                    "185000000",
                    "under_offer",
                    "Villa 5 pièces avec piscine",
                    "house",
                    "Douala",
                    "Bonapriso",
                    "420",
                    5,
                ),
                (
                    "Jean-Pierre Kamdem",
                    "sale",
                    False,
                    "45000000",
                    "active",
                    "Terrain titré 600 m²",
                    "land",
                    "Yaoundé",
                    "Odza",
                    None,
                    None,
                ),
                (
                    "SCI Horizon",
                    "rental",
                    True,
                    "650000",
                    "active",
                    "Bureaux 180 m² Akwa",
                    "office",
                    "Douala",
                    "Akwa",
                    "180",
                    6,
                ),
                (
                    "Marie Ngo Nlend",
                    "sale",
                    False,
                    "68000000",
                    "completed",
                    "Appartement 4 pièces",
                    "apartment",
                    "Yaoundé",
                    "Bastos",
                    "140",
                    4,
                ),
            )
        ):
            m = self.o(
                "real_estate_agency.Mandate",
                number=f"MAN-2026-{i + 1:04d}",
                owner=self.c(owner),
                kind=kind,
                exclusive=excl,
                start_date=self.d(-120 + 20 * i),
                end_date=self.d(240),
                asking_price=D(price),
                currency="XAF",
                commission_rate=D("5" if kind == "sale" else "0"),
                commission_fixed=D("0" if kind == "sale" else "650000"),
                agent=self.u,
                status=status,
            )
            mandates.append(
                self.o(
                    "real_estate_agency.Listing",
                    mandate=m,
                    title=title,
                    property_type=ptype,
                    city=city,
                    district=district,
                    surface=D(surface) if surface else None,
                    land_surface=D("600") if ptype == "land" else None,
                    rooms=rooms,
                    price=D(price),
                    title_deed="TF 12345/Wouri" if ptype != "office" else "",
                    published=status != "completed",
                    description=f"{title} à {district}, {city}.",
                )
            )
        for who, kind, ptype, city, budget, status in (
            ("Paul Essomba", "sale", "house", "Douala", "200000000", "open"),
            ("Clarisse Fouda", "rental", "apartment", "Yaoundé", "400000", "open"),
            ("Société Alucam", "rental", "office", "Douala", "800000", "won"),
        ):
            self.o(
                "real_estate_agency.Lead",
                contact=self.c(who),
                kind=kind,
                property_type=ptype,
                city=city,
                budget_max=D(budget),
                status=status,
            )
        for li, who, day, interest, status in (
            (0, "Paul Essomba", -10, 5, "done"),
            (0, "Hervé Tchinda", -6, 3, "done"),
            (2, "Société Alucam", -3, 4, "done"),
            (1, "Grâce Mvondo", 2, 0, "planned"),
        ):
            self.o(
                "real_estate_agency.Visit",
                listing=mandates[li],
                visitor=self.c(who),
                agent=self.u,
                scheduled_at=self.t(day, 10),
                interest=interest,
                status=status,
                feedback="Intéressé, demande les documents du titre foncier." if interest and interest >= 4 else "",
            )
        self.o(
            "real_estate_agency.Offer",
            listing=mandates[0],
            buyer=self.c("Paul Essomba"),
            amount=D("175000000"),
            valid_until=self.d(10),
            status="submitted",
            conditions="Sous réserve d'obtention du prêt.",
        )
        won = self.o(
            "real_estate_agency.Offer",
            listing=mandates[3],
            buyer=self.c("Awa Bello"),
            amount=D("66000000"),
            valid_until=self.d(-30),
            status="accepted",
        )
        deal = self.o(
            "real_estate_agency.Deal",
            number="VTE-2026-0001",
            offer=won,
            price=D("66000000"),
            commission=D("3300000"),
            notary=self.c("Maître Ebanda, notaire"),
            deed_date=self.d(-12),
            status="signed",
        )
        self.o("real_estate_agency.AgentCommission", deal=deal, agent=self.u, rate=D("30"), amount=D("990000"))

    # ── 101 BTP / chantiers ───────────────────────────────────────────────────────────────
    def construction(self):
        if self.has("construction.Site"):
            return False
        units = {}
        for code, name in (
            ("m3", "Mètre cube"),
            ("m2", "Mètre carré"),
            ("ml", "Mètre linéaire"),
            ("ff", "Forfait"),
            ("kg", "Kilogramme"),
        ):
            units[code] = self.m("construction.WorkUnit").objects.filter(entity=self.e, code=code).first() or self.o(
                "construction.WorkUnit", code=code, name=name
            )
        cement = self.p("QNC-CIMENT", "Ciment CPJ 42,5 (sac 50 kg)", "5200", "4600", 200)
        sites = []
        for code, name, client, addr, start, end, amount, status in (
            (
                "CH-2026-01",
                "Immeuble R+4 Bonamoussadi",
                "SCI Les Palmiers",
                "Bonamoussadi, Douala",
                -150,
                210,
                "480000000",
                "in_progress",
            ),
            (
                "CH-2026-02",
                "Réhabilitation école publique de Mvog-Ada",
                "Commune de Yaoundé 4",
                "Mvog-Ada, Yaoundé",
                -40,
                80,
                "95000000",
                "in_progress",
            ),
            (
                "CH-2026-03",
                "Clôture et guérite, entrepôt Bonabéri",
                "Brasseries Équatoriales",
                "Bonabéri, Douala",
                20,
                60,
                "28000000",
                "planned",
            ),
        ):
            sites.append(
                self.o(
                    "construction.Site",
                    code=code,
                    name=name,
                    client=self.c(client),
                    address=addr,
                    planned_start=self.d(start),
                    planned_end=self.d(end),
                    contract_amount=D(amount),
                    currency="XAF",
                    tax_rate=D("19.25"),
                    retention_rate=D("5"),
                    advance_amount=D(amount) * D("0.1"),
                    status=status,
                )
            )
        est = self.o(
            "construction.Estimate",
            number="DEV-2026-0001",
            site=sites[0],
            title="Gros œuvre",
            status="accepted",
            total=D("0"),
        )
        total, lines = D(0), []
        for lot, code, desc, unit, q, pr in (
            ("Terrassement", "1.1", "Fouilles en rigole", "m3", "320", "6500"),
            ("Fondations", "2.1", "Béton armé dosé à 350 kg/m³", "m3", "180", "185000"),
            ("Élévation", "3.1", "Maçonnerie d'agglos de 15", "m2", "2400", "9500"),
            ("Élévation", "3.2", "Poteaux et poutres BA", "m3", "95", "210000"),
        ):
            amt = D(q) * D(pr)
            total += amt
            lines.append(
                (
                    self.o(
                        "construction.EstimateLine",
                        estimate=est,
                        lot=lot,
                        code=code,
                        description=desc,
                        unit=units[unit],
                        quantity=D(q),
                        unit_price=D(pr),
                        amount=amt,
                    ),
                    D(q),
                    D(pr),
                )
            )
        type(est).objects.filter(pk=est.pk).update(total=total)
        prev = D(0)
        for k, (pct, status) in enumerate(((D("0.25"), "invoiced"), (D("0.45"), "validated"))):
            cum = (total * pct).quantize(D("1"))
            st = self.o(
                "construction.ProgressStatement",
                number=f"SIT-2026-{k + 1:04d}",
                site=sites[0],
                period_end=self.d(-60 + 30 * k),
                cumulative=cum,
                previous=prev,
                period_amount=cum - prev,
                retention=((cum - prev) * D("0.05")).quantize(D("1")),
                advance_recovery=((cum - prev) * D("0.1")).quantize(D("1")),
                net_untaxed=((cum - prev) * D("0.85")).quantize(D("1")),
                status=status,
            )
            for line, q, pr in lines:
                self.o(
                    "construction.StatementLine",
                    statement=st,
                    item=line,
                    cumulative_quantity=(q * pct).quantize(D("0.01")),
                    cumulative_amount=(q * pct * pr).quantize(D("1")),
                )
            prev = cum
        self.o(
            "construction.Subcontract",
            site=sites[0],
            subcontractor=self.c("Électricité Générale du Littoral"),
            scope="Électricité courants forts et faibles",
            amount=D("38000000"),
            retention_rate=D("5"),
            approved_by_client=True,
            paid=D("9500000"),
            status="active",
        )
        self.o(
            "construction.Subcontract",
            site=sites[1],
            subcontractor=self.c("Plomberie Ndjock"),
            scope="Sanitaires",
            amount=D("6500000"),
            status="draft",
        )
        for day, weather, workforce, works in (
            (-2, "Ensoleillé", 34, "Coulage dalle haute R+2, zone B."),
            (-1, "Averses l'après-midi", 28, "Ferraillage poteaux R+3 ; arrêt 2 h pour pluie."),
            (0, "Nuageux", 31, "Maçonnerie R+2, façade nord."),
        ):
            self.o(
                "construction.SiteDiary",
                site=sites[0],
                date=self.d(day),
                weather=weather,
                workforce=workforce,
                works_done=works,
                incidents="" if day else "Pluie : arrêt du coulage.",
            )
        self.o("construction.MaterialIssue", site=sites[0], product=cement, quantity=D(60), date=self.d(-2))

    # ── 102 Syndic de copropriété ─────────────────────────────────────────────────────────
    def condominium(self):
        if self.has("condominium.Condominium"):
            return False
        co = self.o(
            "condominium.Condominium",
            code="COP-HIBISCUS",
            name="Résidence Les Hibiscus",
            address="Quartier Bastos, Yaoundé",
            registration="SC-2019-0042",
            works_fund_rate=D("5"),
        )
        owners = ["Jean Mbarga", "Awa Bello", "Paul Essomba", "Clarisse Fouda", "Hervé Tchinda", "Pharmacie Bastos"]
        lots = [
            self.o("condominium.Lot", condominium=co, number=n, kind=k, floor=f, owner=self.c(owners[i]), shares=s)
            for i, (n, k, f, s) in enumerate(
                (
                    ("A01", "apartment", "1", 180),
                    ("A02", "apartment", "1", 180),
                    ("A11", "apartment", "2", 200),
                    ("A12", "apartment", "2", 200),
                    ("A21", "apartment", "3", 140),
                    ("C01", "shop", "RDC", 100),
                )
            )
        ]
        gen = self.o(
            "condominium.AllocationKey", condominium=co, code="generales", name="Charges générales", is_general=True
        )
        lift = self.o("condominium.AllocationKey", condominium=co, code="ascenseur", name="Ascenseur")
        for lot in lots:
            self.o("condominium.KeyShare", key=gen, lot=lot, shares=lot.shares)
            if lot.kind == "apartment":
                self.o("condominium.KeyShare", key=lift, lot=lot, shares=lot.shares)
        budget = self.o("condominium.Budget", condominium=co, year=self.today.year, total=D("12600000"), status="voted")
        for key, label, amount in (
            (gen, "Gardiennage", "4800000"),
            (gen, "Électricité des parties communes", "2400000"),
            (gen, "Entretien des espaces verts", "1800000"),
            (lift, "Contrat d'entretien ascenseur", "3600000"),
        ):
            self.o("condominium.BudgetLine", budget=budget, key=key, label=label, amount=D(amount))
        total_shares = sum(lot.shares for lot in lots)
        for q, status in ((1, "issued"), (2, "issued"), (3, "issued"), (4, "draft")):
            amount = D("3150000")
            call = self.o(
                "condominium.FundCall",
                number=f"APF-{self.today.year}-{q:02d}",
                condominium=co,
                kind="budget",
                budget=budget,
                fraction=D("0.25"),
                key=gen,
                amount=amount,
                label=f"Appel de fonds T{q}",
                due_date=dt.date(self.today.year, 3 * q - 2, 15),
                total=amount,
                status=status,
            )
            if status == "issued":
                for lot in lots:
                    self.o(
                        "condominium.CallShare",
                        call=call,
                        lot=lot,
                        owner=lot.owner,
                        amount=(amount * lot.shares / total_shares).quantize(D("1")),
                    )
        for label, key, sup, amount, day in (
            ("Gardiennage – novembre", gen, "Sécurité Gardiennage du Littoral", "400000", -25),
            ("Facture ENEO parties communes", gen, "ENEO Cameroun", "195000", -18),
            ("Révision trimestrielle ascenseur", lift, "Ascenseurs du Cameroun", "900000", -12),
        ):
            self.o(
                "condominium.Expense",
                condominium=co,
                budget=budget,
                key=key,
                supplier=self.c(sup),
                date=self.d(day),
                label=label,
                amount=D(amount),
                account="615",
            )
        ag = self.o(
            "condominium.Assembly",
            condominium=co,
            kind="ordinary",
            date=self.t(-60, 17),
            place="Salle commune, RDC",
            convened_on=self.d(-81),
            present_shares=820,
            status="held",
            minutes="Approbation des comptes, vote du budget, travaux de toiture.",
        )
        res = []
        for i, (title, maj, pour, contre, abst, result) in enumerate(
            (
                ("Approbation des comptes de l'exercice", "simple", 820, 0, 0, "adopted"),
                ("Vote du budget prévisionnel", "simple", 720, 100, 0, "adopted"),
                ("Réfection de la toiture du bâtiment A", "absolute", 640, 180, 0, "adopted"),
            )
        ):
            res.append(
                self.o(
                    "condominium.Resolution",
                    assembly=ag,
                    order=i + 1,
                    title=title,
                    majority=maj,
                    shares_for=pour,
                    shares_against=contre,
                    shares_abstain=abst,
                    result=result,
                )
            )
        for lot, choice in zip(lots, ("for", "for", "for", "against", "for", "for"), strict=True):
            self.o("condominium.Vote", resolution=res[2], lot=lot, choice=choice)
        self.o(
            "condominium.Works",
            condominium=co,
            title="Réfection de la toiture du bâtiment A",
            resolution=res[2],
            contractor=self.c("Toitures et Étanchéité du Centre"),
            budget_amount=D("7800000"),
            status="approved",
        )
        self.o(
            "condominium.Assembly",
            condominium=co,
            kind="extraordinary",
            date=self.t(25, 17),
            place="Salle commune, RDC",
            convened_on=self.d(4),
            status="convened",
        )
