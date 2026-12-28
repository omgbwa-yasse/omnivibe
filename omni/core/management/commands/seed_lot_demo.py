"""Demo data of the lot of 27/12/2026: Manufacturing (144), Church (145), the care sub-domains of the
Hospital (maternity, vaccination, imaging, theatre) and the add-ons accounting_analysis, accounting_sycebnl,
budgets_control, internal_audit_analytics, sales_retail and bookstore.

Idempotent: a block that already has data in the entity is skipped. Records go through the business
services and workflows, so numbers, stock, costs and states are those the users will see."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal as D

from django.apps import apps
from django.db import transaction

from .seed_sector_demo import Command as SectorCommand

BLOCKS = (
    ("modules.manufacturing", "manufacturing"),
    ("modules.hospital", "hospital_care"),
    ("modules.church", "church"),
    ("addons.accounting_analysis", "accounting_analysis"),
    ("addons.accounting_sycebnl", "accounting_sycebnl"),
    ("addons.budgets_control", "budgets_control"),
    ("addons.internal_audit_analytics", "internal_audit_analytics"),
    ("addons.sales_retail", "sales_retail"),
    ("addons.bookstore", "bookstore"),
)


class Command(SectorCommand):
    help = "Seed the modules and add-ons of the 27/12 lot with realistic data (entity 1)."

    def handle(self, *args, entity: int = 1, **opts):
        from django.contrib.auth import get_user_model
        from django.utils import timezone

        from omni.core.models import Entity

        self.e = Entity.objects.get(pk=entity)
        self.u = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
        self.today = timezone.localdate()
        for app, name in BLOCKS:
            if not apps.is_installed(app):
                continue
            try:
                with transaction.atomic():
                    from importlib import import_module

                    try:
                        import_module(f"{app}.defaults").install(self.e)
                    except ModuleNotFoundError:
                        pass
                    done = getattr(self, name)()
                self.stdout.write(f"{name}: {'data already present, skipped' if done is False else 'ok'}")
            except Exception as exc:  # noqa: BLE001 — report and go on with the next block
                self.stdout.write(self.style.ERROR(f"{name}: {type(exc).__name__}: {exc}"))

    def save(self, obj, validate=None):
        if validate:
            validate(obj)
        if hasattr(obj, "created_by_id") and not obj.created_by_id:
            obj.created_by = self.u
        obj.save()
        return obj

    # ── 144 Fabrication ───────────────────────────────────────────────────────────────────
    def manufacturing(self):
        if self.has("manufacturing.Bom"):
            return False
        from modules.manufacturing import services as s
        from modules.manufacturing.models import Bom, BomLine, ManufacturingOrder, RoutingStep, Workcenter
        from modules.manufacturing.workflows import bom_flow, order_flow

        wc = {}
        for code, name, cost in (
            ("decoupe", "Scie et découpe", "4500"),
            ("assemblage", "Atelier d'assemblage", "3500"),
            ("finition", "Ponçage et vernis", "3000"),
        ):
            wc[code] = self.o("manufacturing.Workcenter", code=code, name=name, hourly_cost=D(cost))
        Workcenter.objects.filter(entity=self.e, code="atelier").update(is_active=False)
        wood = self.p("MP-PLANCHE", "Planche d'iroko (2 m)", "0", "6500", qty=400)
        screw = self.p("MP-VIS", "Vis à bois 4×40", "0", "15", qty=8000)
        glue = self.p("MP-COLLE", "Colle vinylique (kg)", "0", "2500", qty=60)
        varnish = self.p("MP-VERNIS", "Vernis (litre)", "0", "4800", qty=80)
        chair = self.p("PF-CHAISE", "Chaise d'école en iroko", "28000", "0")
        bench = self.p("PF-TABLE-BANC", "Table-banc 2 places", "65000", "0")

        def bom(code, product, lines, steps):
            b = Bom.objects.create(entity=self.e, code=code, product=product, created_by=self.u)
            for comp, qty, loss in lines:
                BomLine.objects.create(entity=self.e, bom=b, component=comp, quantity=D(qty), scrap_rate=D(loss))
            for seq, (name, centre, minutes) in enumerate(steps, 1):
                RoutingStep.objects.create(
                    entity=self.e, bom=b, sequence=seq * 10, name=name, workcenter=wc[centre], minutes=D(minutes)
                )
            return bom_flow.run(b, "activate", actor=self.u)

        b_chair = bom(
            "NOM-CHAISE",
            chair,
            [(wood, "1.5", "5"), (screw, "16", "10"), (glue, "0.1", "0"), (varnish, "0.2", "0")],
            [
                ("Découpe des pièces", "decoupe", 25),
                ("Assemblage", "assemblage", 35),
                ("Ponçage et vernis", "finition", 30),
            ],
        )
        b_bench = bom(
            "NOM-TABLE-BANC",
            bench,
            [(wood, "4", "5"), (screw, "40", "10"), (glue, "0.3", "0"), (varnish, "0.5", "0")],
            [
                ("Découpe des pièces", "decoupe", 60),
                ("Assemblage", "assemblage", 90),
                ("Ponçage et vernis", "finition", 60),
            ],
        )

        def mo(b, qty, origin, days):
            return ManufacturingOrder.objects.create(
                entity=self.e,
                bom=b,
                quantity=D(qty),
                origin=origin,
                planned_start=self.d(days),
                planned_end=self.d(days + 5),
                created_by=self.u,
            )

        # Done: 40 chairs for the Lycée Joss (one chair scrapped at assembly)
        done = order_flow.run(mo(b_chair, 40, "Commande Lycée Joss", -12), "confirm", actor=self.u)
        for wo, minutes, scrap in zip(
            done.work_orders.order_by("sequence"), (1050, 1500, 1260), (0, 1, 0), strict=False
        ):
            s.start_work_order(wo, self.u, {"operator": "Équipe Ndjock"})
            wo.refresh_from_db()
            s.finish_work_order(
                wo,
                self.u,
                {"actual_minutes": str(minutes), "good_quantity": str(40 - scrap), "scrap_quantity": str(scrap)},
            )
        self.o(
            "manufacturing.QualityCheck",
            order=done,
            point=self.m("manufacturing.ControlPoint").objects.get(entity=self.e, code="poids"),
            measured="Dimensions conformes",
            result="pass",
            date=self.d(-8),
        )
        order_flow.run(done, "finish", actor=self.u)
        # In progress: 15 table-benches, cut done, assembly running
        run = order_flow.run(mo(b_bench, 15, "Commande Mairie de Douala 1er", -3), "confirm", actor=self.u)
        first, second, _third = run.work_orders.order_by("sequence")
        s.start_work_order(first, self.u, {"operator": "Paul Ekwalla"})
        first.refresh_from_db()
        s.finish_work_order(first, self.u, {"actual_minutes": "980", "good_quantity": "15"})
        s.start_work_order(second, self.u, {"operator": "Jean Mbida"})
        # Confirmed and draft
        order_flow.run(mo(b_chair, 60, "Commande Collège Libermann", 2), "confirm", actor=self.u)
        mo(b_bench, 10, "Stock de sécurité", 9)
        reasons = self.m("manufacturing.DowntimeReason").objects
        for days, centre, code, minutes, note in (
            (-10, "decoupe", "panne", 95, "Courroie de la scie cassée"),
            (-9, "assemblage", "energie", 120, "Délestage ENEO"),
            (-2, "decoupe", "reglage", 30, "Changement de lame"),
        ):
            self.o(
                "manufacturing.Downtime",
                workcenter=wc[centre],
                reason=reasons.get(entity=self.e, code=code),
                date=self.d(days),
                minutes=D(minutes),
                notes=note,
            )
        self.o(
            "manufacturing.ScrapRecord",
            order=run,
            product=wood,
            quantity=D("2"),
            date=self.d(-2),
            reason=self.m("manufacturing.ScrapReason").objects.get(entity=self.e, code="matiere"),
        )

    # ── 39 Santé : maternité, vaccination, imagerie, bloc ─────────────────────────────────
    def hospital_care(self):
        if self.has("hospital.Pregnancy") or self.has("hospital.ImagingRequest"):
            return False
        from modules.hospital import care as c
        from modules.hospital.models import (
            AntenatalVisit,
            Delivery,
            Encounter,
            ImagingRequest,
            Newborn,
            Patient,
            Pregnancy,
            Surgery,
            Vaccination,
            Vaccine,
        )
        from modules.hospital.workflows import imaging_flow, surgery_flow
        from omni.vertical import assign_number

        def patient(name, birth, sex):
            p = Patient.objects.filter(entity=self.e, contact__name=name).first()
            if p:
                return p
            p = Patient(entity=self.e, contact=self.c(name), birth_date=birth, sex=sex, created_by=self.u)
            assign_number(p, module="hospital", setting="numbering.patient_pattern", name="patient")
            p.save()
            return p

        mums = [
            patient("Rachel Ngo Bayiha", dt.date(1994, 4, 12), "f"),
            patient("Clarisse Ewodo", dt.date(1999, 9, 3), "f"),
            patient("Mireille Tchamba", dt.date(1988, 1, 25), "f"),
        ]
        # Ongoing pregnancies with their antenatal visits
        for mum, weeks, risk, factors in (
            (mums[0], 32, "low", ""),
            (mums[1], 18, "high", "Hypertension, 1re grossesse"),
        ):
            preg = self.save(
                Pregnancy(
                    entity=self.e,
                    patient=mum,
                    last_period=self.d(-weeks * 7),
                    gravida=2,
                    para=1,
                    risk=risk,
                    risk_factors=factors,
                ),
                c.validate_pregnancy,
            )
            for back in range(weeks * 7 - 70, 0, -28):
                self.save(
                    AntenatalVisit(
                        entity=self.e,
                        pregnancy=preg,
                        date=self.d(-back),
                        weight=D("68.5"),
                        blood_pressure="12/8" if risk == "low" else "14/9",
                        fetal_heart_rate=142,
                    ),
                    c.validate_visit,
                )
        # Delivered: Mireille, a girl, 3 kg 250
        preg = self.save(
            Pregnancy(entity=self.e, patient=mums[2], last_period=self.d(-283), gravida=3, para=2), c.validate_pregnancy
        )
        birth = self.save(
            Delivery(entity=self.e, pregnancy=preg, date=self.t(-4, 6, 40), mode="vaginal", blood_loss_ml=300),
            c.validate_delivery,
        )
        baby = self.save(
            Newborn(entity=self.e, delivery=birth, sex="f", weight_g=3250, apgar_1=8, apgar_5=10), c.validate_newborn
        )
        # Vaccinations of the newborn and of an older child (one dose overdue)
        vac = {v.code: v for v in Vaccine.objects.filter(entity=self.e)}
        for code in ("bcg", "vpo"):
            self.save(
                Vaccination(
                    entity=self.e,
                    patient=baby.patient,
                    vaccine=vac[code],
                    dose_number=1,
                    date=self.d(-3),
                    lot_number=f"{code.upper()}-2611",
                    given_by=self.u,
                ),
                c.validate_vaccination,
            )
        child = patient("Junior Fouda", self.d(-120), "m")
        for code, dose, age in (
            ("bcg", 1, 0),
            ("vpo", 1, 0),
            ("vpo", 2, 42),
            ("penta", 1, 42),
            ("pcv", 1, 42),
            ("rota", 1, 42),
        ):
            self.save(
                Vaccination(
                    entity=self.e,
                    patient=child,
                    vaccine=vac[code],
                    dose_number=dose,
                    date=child.birth_date + dt.timedelta(days=age),
                    lot_number="LOT-2608",
                ),
                c.validate_vaccination,
            )
        # Imaging: one reported, one scheduled, one urgent request
        modality = {m.code: m for m in self.m("hospital.ImagingModality").objects.filter(entity=self.e)}
        others = list(Patient.objects.filter(entity=self.e).exclude(sex="f")[:2]) or [child]
        enc = Encounter.objects.filter(entity=self.e, status="open").first()
        req = ImagingRequest.objects.create(
            entity=self.e,
            patient=enc.patient if enc else others[0],
            encounter=enc,
            modality=modality["radio"],
            exam="Radiographie du thorax de face",
            clinical_info="Toux persistante depuis 3 semaines",
            created_by=self.u,
        )
        assign_number(req, module="hospital", setting="numbering.imaging_pattern", name="imaging")
        req.save()
        req = imaging_flow.run(req, "perform", actor=self.u)
        ImagingRequest.objects.filter(pk=req.pk).update(
            report="Pas d'opacité parenchymateuse. Cœur de taille normale. Culs-de-sac libres.",
            conclusion="Radiographie thoracique normale.",
        )
        imaging_flow.run(req, "report", actor=self.u)
        for pat, mod, exam, urgent, when in (
            (mums[1], "echo", "Échographie obstétricale du 2e trimestre", False, 2),
            (others[0], "scanner", "Scanner cérébral sans injection", True, None),
        ):
            r = ImagingRequest(
                entity=self.e,
                patient=pat,
                modality=modality[mod],
                exam=exam,
                urgent=urgent,
                scheduled_at=self.t(when, 10) if when else None,
                created_by=self.u,
            )
            assign_number(r, module="hospital", setting="numbering.imaging_pattern", name="imaging")
            r.save()
            if when:
                imaging_flow.run(r, "schedule", actor=self.u)
        # Theatre: one done this week, two planned
        room = {r.code: r for r in self.m("hospital.OperatingRoom").objects.filter(entity=self.e)}
        rows = [
            (others[0], "bloc1", "Cure de hernie inguinale", -2, 8, 75, "done"),
            (mums[1], "bloc2", "Cerclage du col", 1, 9, 45, "planned"),
            (others[-1], "bloc1", "Appendicectomie", 1, 11, 60, "planned"),
        ]
        for pat, rc, proc, day, hour, minutes, state in rows:
            sg = Surgery(
                entity=self.e,
                patient=pat,
                room=room[rc],
                procedure=proc,
                planned_at=self.t(day, hour),
                planned_minutes=minutes,
                surgeon=self.u,
                anaesthesia="spinal",
                asa_score=1,
            )
            c.validate_surgery(sg)
            assign_number(sg, module="hospital", setting="numbering.surgery_pattern", name="surgery")
            self.save(sg)
            if state == "done":
                Surgery.objects.filter(pk=sg.pk).update(sign_in=True)
                surgery_flow.run(sg, "start", actor=self.u)
                Surgery.objects.filter(pk=sg.pk).update(
                    time_out=True,
                    sign_out=True,
                    operative_report="Incision inguinale droite, réintégration du sac, plastie selon Lichtenstein.",
                )
                surgery_flow.run(sg, "finish", actor=self.u)

    # ── 145 Église ────────────────────────────────────────────────────────────────────────
    def church(self):
        if self.has("church.Member"):
            return False
        from modules.church import services as s
        from modules.church.models import (
            Contribution,
            Fund,
            Group,
            GroupKind,
            GroupMembership,
            Household,
            Member,
            Pledge,
            PrayerRequest,
            SacramentRecord,
            SacramentType,
            Service,
            ServiceType,
        )
        from modules.church.workflows import member_flow

        fams = {
            n: Household.objects.create(entity=self.e, name=f"Famille {n}", address=a, created_by=self.u)
            for n, a in (("Mbarga", "Bonamoussadi"), ("Etoundi", "Makepe"), ("Nkoulou", "Akwa"))
        }
        people = [
            ("Jean Mbarga", "Mbarga", "head", "m", 1978),
            ("Pauline Mbarga", "Mbarga", "spouse", "f", 1982),
            ("Samuel Mbarga", "Mbarga", "child", "m", 2008),
            ("Thérèse Etoundi", "Etoundi", "head", "f", 1965),
            ("Daniel Nkoulou", "Nkoulou", "head", "m", 1990),
            ("Esther Nkoulou", "Nkoulou", "spouse", "f", 1993),
            ("Brice Kamga", None, "other", "m", 2001),
            ("Aïcha Bello", None, "other", "f", 1998),
        ]
        members = {}
        for name, fam, role, sex, year in people:
            m = self.save(
                Member(
                    entity=self.e,
                    contact=self.c(name),
                    household=fams.get(fam),
                    household_role=role,
                    sex=sex,
                    birth_date=dt.date(year, 5, 1),
                    first_visit=self.d(-900),
                ),
                s.validate_member,
            )
            members[name] = m
        bap = SacramentType.objects.get(entity=self.e, code="bapteme")
        for name in list(members)[:6]:
            self.save(
                SacramentRecord(
                    entity=self.e,
                    type=bap,
                    member=members[name],
                    date=self.d(-700),
                    place="Temple de Bonamoussadi",
                    officiant="Pasteur Ndi Samba",
                ),
                s.validate_sacrament,
            )
            member_flow.run(members[name], "admit", actor=self.u)
        member_flow.run(members["Brice Kamga"], "attend", actor=self.u)
        self.save(
            SacramentRecord(
                entity=self.e,
                type=SacramentType.objects.get(entity=self.e, code="mariage"),
                member=members["Daniel Nkoulou"],
                spouse=members["Esther Nkoulou"],
                date=self.d(-400),
                place="Temple de Bonamoussadi",
                officiant="Pasteur Ndi Samba",
                witnesses="Jean Mbarga, Thérèse Etoundi",
            ),
            s.validate_sacrament,
        )
        kinds = {k.code: k for k in GroupKind.objects.filter(entity=self.e)}
        groups = [
            Group.objects.create(
                entity=self.e, code=c, name=n, kind=kinds[k], leader=members[lead], meeting=meet, created_by=self.u
            )
            for c, n, k, lead, meet in (
                ("CHO", "Chorale Hosanna", "chorale", "Pauline Mbarga", "Jeudi 18 h"),
                ("JEU", "Jeunesse Lumière", "jeunesse", "Daniel Nkoulou", "Samedi 15 h"),
                ("CEL-MAK", "Cellule de Makepe", "cellule", "Thérèse Etoundi", "Mercredi 19 h, chez Mme Etoundi"),
            )
        ]
        for g, names in (
            (groups[0], ["Pauline Mbarga", "Esther Nkoulou", "Thérèse Etoundi"]),
            (groups[1], ["Samuel Mbarga", "Daniel Nkoulou", "Brice Kamga"]),
            (groups[2], ["Thérèse Etoundi", "Jean Mbarga", "Pauline Mbarga"]),
        ):
            for n in names:
                GroupMembership.objects.create(
                    entity=self.e,
                    group=g,
                    member=members[n],
                    joined_on=self.d(-300),
                    role="Responsable" if g.leader_id == members[n].pk else "Membre",
                )
        sunday = ServiceType.objects.get(entity=self.e, code="dominical")
        funds = {f.code: f for f in Fund.objects.filter(entity=self.e)}
        build = Pledge.objects.create(
            entity=self.e,
            member=members["Jean Mbarga"],
            fund=funds["construction"],
            amount=D("500000"),
            start=self.d(-120),
            end=self.d(240),
            created_by=self.u,
        )
        admitted = [m for m in members.values() if m.status != "visitor"]
        for week in range(8, 0, -1):
            day = self.d(-((self.today.weekday() + 1) % 7) - 7 * (week - 1))
            svc = Service.objects.create(
                entity=self.e,
                type=sunday,
                date=day,
                theme="Marcher par la foi",
                preacher="Pasteur Ndi Samba",
                men=110 + week * 3,
                women=160 + week * 2,
                children=70,
                visitors=week % 3,
                created_by=self.u,
            )
            present = [m.pk for i, m in enumerate(admitted) if week > 2 or i % 2 == 0]
            s.mark_attendance(svc, self.u, {"member_ids": present})
            for m, fund, amount in (
                (members["Jean Mbarga"], "dime", "45000"),
                (members["Daniel Nkoulou"], "dime", "30000"),
                (None, "offrande", "185000"),
            ):
                self.save(
                    Contribution(
                        entity=self.e,
                        member=m,
                        fund=funds[fund],
                        service=svc,
                        date=day,
                        amount=D(amount),
                        method="cash",
                    ),
                    s.validate_gift,
                )
            if week % 2 == 0:
                self.save(
                    Contribution(
                        entity=self.e,
                        member=members["Jean Mbarga"],
                        fund=funds["construction"],
                        pledge=build,
                        date=day,
                        amount=D("50000"),
                        method="mobile",
                        reference=f"OM-{day:%m%d}",
                    ),
                    s.validate_gift,
                )
        for subject, who, state in (
            ("Guérison de ma mère hospitalisée à Laquintinie", "Aïcha Bello", "open"),
            ("Réussite au concours de l'ENS", "Samuel Mbarga", "answered"),
            ("Travail pour mon mari", "Esther Nkoulou", "open"),
        ):
            pr = PrayerRequest.objects.create(
                entity=self.e,
                member=members.get(who),
                requester=who,
                subject=subject,
                date=self.d(-20),
                created_by=self.u,
            )
            if state == "answered":
                PrayerRequest.objects.filter(pk=pr.pk).update(status="answered", testimony="Admis sur liste principale")
        self.o(
            "church.PastoralVisit",
            member=members["Thérèse Etoundi"],
            date=self.d(-6),
            visitor=self.u,
            reason="Deuil",
            notes="Décès de son frère à Bafia. Accompagnement prévu.",
            follow_up=self.d(8),
        )

    # ── Analyse financière ────────────────────────────────────────────────────────────────
    def accounting_analysis(self):
        if self.has("accounting_analysis.BalanceImport"):
            return False
        from addons.accounting_analysis import services as s
        from addons.accounting_analysis.models import BalanceImport

        bi = BalanceImport.objects.create(
            entity=self.e,
            name="Quincaillerie Moderne SARL",
            period_end=dt.date(self.today.year - 1, 12, 31),
            created_by=self.u,
            notes="Balance remise par le client pour le dossier de crédit.",
        )
        rows = [
            ("101", "Capital", 0, 10000000, 0, 10000000),
            ("162", "Emprunt bancaire", 0, 6000000, 0, 7500000),
            ("244", "Matériel et mobilier", 9500000, 0, 9500000, 0),
            ("284", "Amortissements", 0, 3200000, 0, 2300000),
            ("311", "Marchandises", 7800000, 0, 6100000, 0),
            ("411", "Clients", 5400000, 0, 3900000, 0),
            ("401", "Fournisseurs", 0, 4600000, 0, 3800000),
            ("521", "Banque", 3100000, 0, 4200000, 0),
            ("571", "Caisse", 450000, 0, 380000, 0),
            ("701", "Ventes de marchandises", 0, 48000000, 0, 41000000),
            ("601", "Achats de marchandises", 33500000, 0, 29000000, 0),
            ("6031", "Variation de stocks", -1700000, 0, -900000, 0),
            ("622", "Loyers", 2400000, 0, 2400000, 0),
            ("624", "Entretien", 650000, 0, 500000, 0),
            ("641", "Impôts et taxes", 900000, 0, 800000, 0),
            ("661", "Salaires", 6200000, 0, 5600000, 0),
            ("681", "Dotations", 900000, 0, 900000, 0),
            ("671", "Intérêts", 720000, 0, 850000, 0),
            ("891", "Impôt sur le résultat", 780000, 0, 570000, 0),
        ]
        tot = [sum(r[i] for r in rows) for i in (2, 3, 4, 5)]
        rows.append(
            (
                "1301",
                "Résultat (équilibre)",
                max(tot[1] - tot[0], 0),
                max(tot[0] - tot[1], 0),
                max(tot[3] - tot[2], 0),
                max(tot[2] - tot[3], 0),
            )
        )
        csv = "\n".join(";".join(str(v) for v in r) for r in rows)
        out = s.import_lines(bi, self.u, {"csv": csv})
        if out["errors"]:
            raise ValueError(out["errors"])

    # ── SYCEBNL ───────────────────────────────────────────────────────────────────────────
    def accounting_sycebnl(self):
        if self.has("accounting_sycebnl.Grant"):
            return False
        from addons.accounting_sycebnl import services as s
        from addons.accounting_sycebnl.models import CashCategory, CashEntry, Grant, GrantMovement
        from addons.accounting_sycebnl.workflows import grant_flow

        g = Grant.objects.create(
            entity=self.e,
            code="AFD-EAU-01",
            name="Adduction d'eau potable à Bonabéri",
            donor=self.c("Agence française de développement"),
            amount=D("25000000"),
            start=self.d(-150),
            end=self.d(215),
            report_due=self.d(30),
            created_by=self.u,
        )
        grant_flow.run(g, "activate", actor=self.u)
        for kind, days, amount, label, line in (
            ("receipt", -140, "12500000", "1re tranche", ""),
            ("use", -120, "4800000", "Forage n°1", "Travaux"),
            ("use", -90, "3150000", "Château d'eau", "Travaux"),
            ("use", -60, "950000", "Formation du comité de gestion", "Formation"),
            ("receipt", -30, "7500000", "2e tranche", ""),
            ("use", -10, "2200000", "Bornes-fontaines", "Travaux"),
        ):
            self.save(
                GrantMovement(
                    entity=self.e,
                    grant=Grant.objects.get(pk=g.pk),
                    kind=kind,
                    date=self.d(days),
                    amount=D(amount),
                    label=label,
                    budget_line=line,
                ),
                s.validate_movement,
            )
        g2 = Grant.objects.create(
            entity=self.e,
            code="FON-SCOL",
            name="Bourses scolaires des orphelins",
            donor=self.c("Fondation Orange Cameroun"),
            kind="gift",
            amount=D("3000000"),
            start=self.d(-60),
            end=self.d(300),
            created_by=self.u,
        )
        grant_flow.run(g2, "activate", actor=self.u)
        cat = {c.code: c for c in CashCategory.objects.filter(entity=self.e)}
        for days, code, label, amount, means in (
            (-40, "cotisations", "Cotisations du trimestre", "420000", "cash"),
            (-35, "subventions", "Subvention de la commune", "1500000", "bank"),
            (-30, "loyer", "Loyer du siège", "150000", "bank"),
            (-25, "dons", "Quête de la journée portes ouvertes", "86500", "cash"),
            (-20, "achats", "Fournitures de bureau", "47000", "cash"),
            (-12, "aides", "Kits scolaires aux bénéficiaires", "320000", "bank"),
            (-5, "transport", "Mission à Édéa", "35000", "cash"),
        ):
            self.save(
                CashEntry(
                    entity=self.e, date=self.d(days), category=cat[code], label=label, amount=D(amount), means=means
                ),
                s.validate_cash,
            )

    # ── Contrôle de gestion ───────────────────────────────────────────────────────────────
    def budgets_control(self):
        if self.has("budgets_control.VarianceAlert"):
            return False
        from addons.budgets_control import services as s

        s.run_controls(entity_id=self.e.pk)

    # ── Audit analytique des écritures ────────────────────────────────────────────────────
    def internal_audit_analytics(self):
        if self.has("internal_audit_analytics.AnalyticRun"):
            return False
        from addons.internal_audit_analytics import services as s
        from addons.internal_audit_analytics.models import AnalyticRun

        run = AnalyticRun.objects.create(
            entity=self.e, start=dt.date(self.today.year, 1, 1), end=self.today, created_by=self.u
        )
        s.execute(run, self.u)

    # ── Commerce de détail ────────────────────────────────────────────────────────────────
    def sales_retail(self):
        if self.has("sales_retail.Packaging"):
            return False
        from addons.sales_retail import services as s
        from addons.sales_retail.models import CustomerCredit, Packaging, Preorder, SupplierReturn
        from addons.sales_retail.workflows import preorder_flow, return_flow

        items = [
            (
                "PAP-CAHIER100",
                "Cahier 100 pages",
                "300",
                "180",
                2000,
                [("Paquet de 10", 10, "2800"), ("Carton de 100", 100, "26000")],
            ),
            ("PAP-STYLO-B", "Stylo à bille bleu", "100", "55", 3000, [("Boîte de 50", 50, "4500")]),
            ("PAP-RAME-A4", "Rame de papier A4 80 g", "3500", "2700", 150, [("Carton de 5 rames", 5, "16500")]),
            ("PAP-CRAIE", "Craie blanche (boîte)", "600", "350", 300, [("Carton de 20 boîtes", 20, "10500")]),
        ]
        prods = {}
        for code, name, price, cost, qty, packs in items:
            prods[code] = self.p(code, name, price, cost, qty=qty)
            for i, (pname, units, pprice) in enumerate(packs):
                Packaging.objects.create(
                    entity=self.e,
                    product=prods[code],
                    name=pname,
                    units=D(units),
                    sale_price=D(pprice),
                    barcode=f"20{len(prods):05d}{i:06d}",
                    created_by=self.u,
                )
        school = self.c("Collège Libermann")
        CustomerCredit.objects.create(entity=self.e, customer=school, limit=D("1500000"), days=45, created_by=self.u)
        CustomerCredit.objects.create(
            entity=self.e, customer=self.c("Ets Ngono Bureautique"), limit=D("300000"), created_by=self.u
        )
        box = Packaging.objects.get(entity=self.e, product=prods["PAP-CAHIER100"], name="Carton de 100")
        s.quick_sale(
            actor=self.u,
            entity=self.e,
            customer=school,
            paid=0,
            origin="retail:demo",
            items=[
                {"product": prods["PAP-CAHIER100"], "packaging": box, "quantity": 5},
                {"product": prods["PAP-CRAIE"], "quantity": 40},
            ],
        )
        s.quick_sale(
            actor=self.u,
            entity=self.e,
            items=[{"product": prods["PAP-STYLO-B"], "quantity": 12}, {"product": prods["PAP-RAME-A4"], "quantity": 2}],
        )
        dico = self.p("LIV-ROBERT-COLL", "Le Robert Collège", "16500", "12000")
        for name, qty, deposit, state in (("Mme Ekambi", 1, "5000", "open"), ("M. Tagne", 2, "10000", "arrived")):
            po = self.save(
                Preorder(
                    entity=self.e,
                    customer=self.c(name),
                    product=dico,
                    quantity=D(qty),
                    deposit=D(deposit),
                    expected_on=self.d(7),
                ),
                s.validate_preorder,
            )
            if state == "arrived":
                preorder_flow.run(po, "arrive", actor=self.u)
        r = self.save(
            SupplierReturn(
                entity=self.e,
                supplier=self.c("Bic Afrique Distribution"),
                product=prods["PAP-STYLO-B"],
                quantity=D("200"),
                reason="damaged",
            ),
            s.validate_return,
        )
        return_flow.run(r, "send", actor=self.u)

    # ── Librairie-papeterie ───────────────────────────────────────────────────────────────
    def bookstore(self):
        if self.has("bookstore.Book"):
            return False
        from addons.bookstore import services as s
        from addons.bookstore.models import (
            Author,
            Book,
            BookAuthor,
            Genre,
            Publisher,
            SchoolLevel,
            SchoolList,
            SchoolListItem,
        )
        from addons.bookstore.workflows import list_flow

        def isbn13(core12: str) -> str:
            return core12 + str((10 - sum((1 if i % 2 == 0 else 3) * int(c) for i, c in enumerate(core12)) % 10) % 10)

        pubs = {
            n: Publisher.objects.create(entity=self.e, name=n, country=c, created_by=self.u)
            for n, c in (("Éditions CLÉ", "CM"), ("Hachette Éducation", "FR"), ("Présence Africaine", "FR"))
        }
        genre = {g.code: g for g in Genre.objects.filter(entity=self.e)}
        level = {lv.code: lv for lv in SchoolLevel.objects.filter(entity=self.e)}
        titles = [
            ("Une vie de boy", "Ferdinand Oyono", "Présence Africaine", "roman", None, "4500", "978270870001"),
            ("Ville cruelle", "Mongo Beti", "Présence Africaine", "roman", None, "4000", "978270870011"),
            (
                "Mathématiques 6e — L'Excellence",
                "Collectif CLÉ",
                "Éditions CLÉ",
                "scolaire",
                "6e",
                "5500",
                "978995620001",
            ),
            ("Français 6e — Le Bon Usage", "Collectif CLÉ", "Éditions CLÉ", "scolaire", "6e", "5200", "978995620011"),
            (
                "Bescherelle — La conjugaison",
                "Bescherelle",
                "Hachette Éducation",
                "parascolaire",
                None,
                "7500",
                "978221895201",
            ),
        ]
        books = {}
        for i, (title, author, pub, g, lv, price, core) in enumerate(titles):
            prod = self.p(f"LIV-{i + 1:03d}", title, price, str(int(D(price) * D("0.7"))), qty=25)
            b = self.save(
                Book(
                    entity=self.e,
                    product=prod,
                    title=title,
                    isbn=isbn13(core),
                    publisher=pubs[pub],
                    genre=genre[g],
                    level=level.get(lv),
                    year=2021 + i % 4,
                    language="fr",
                    on_consignment=pub == "Présence Africaine",
                ),
                s.validate_book,
            )
            a = Author.objects.filter(entity=self.e, name=author).first() or Author.objects.create(
                entity=self.e,
                name=author,
                country="CM" if "CLÉ" in pub or "Oyono" in author or "Beti" in author else "FR",
                created_by=self.u,
            )
            BookAuthor.objects.create(entity=self.e, book=b, author=a)
            books[title] = prod
        notebook = self.p("PAP-CAHIER100", "Cahier 100 pages", "300", "180", qty=2000)
        pack = self.m("sales_retail.Packaging").objects.filter(entity=self.e, product=notebook, units=10).first()
        pen = self.p("PAP-STYLO-B", "Stylo à bille bleu", "100", "55", qty=3000)
        ruler = self.p("PAP-REGLE30", "Règle plate 30 cm", "250", "120", qty=200)
        for school, year, state in (
            ("Collège Libermann", "2026-2027", "published"),
            ("Lycée Joss", "2026-2027", "draft"),
        ):
            sl = SchoolList.objects.create(
                entity=self.e, school=self.c(school), level=level["6e"], school_year=year, created_by=self.u
            )
            for prod, qty, pk, opt in (
                (books["Mathématiques 6e — L'Excellence"], 1, None, False),
                (books["Français 6e — Le Bon Usage"], 1, None, False),
                (notebook, 1, pack, False),
                (pen, 4, None, False),
                (ruler, 1, None, True),
                (books["Bescherelle — La conjugaison"], 1, None, True),
            ):
                SchoolListItem.objects.create(
                    entity=self.e, list=sl, product=prod, packaging=pk, quantity=D(qty), optional=opt, created_by=self.u
                )
            if state == "published":
                sl = list_flow.run(sl, "publish", actor=self.u)
                s.sell_list(sl, self.u, {"kits": 3, "customer_id": self.c("Mme Ewané").pk})
