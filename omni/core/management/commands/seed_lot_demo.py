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
    ("modules.associations", "associations"),
    ("modules.associations", "associations_extensions"),
    ("addons.accounting_analysis", "accounting_analysis"),
    ("addons.accounting_sycebnl", "accounting_sycebnl"),
    ("addons.budgets_control", "budgets_control"),
    ("addons.internal_audit_analytics", "internal_audit_analytics"),
    ("addons.sales_retail", "sales_retail"),
    ("addons.bookstore", "bookstore"),
)

ASSOCIATION_ADDONS = (
    "member_cards",
    "associations_projects",
    "associations_tasks",
    "associations_party",
    "associations_party_forum",
    "associations_portal",
    "associations_elections",
    "associations_forum",
    "associations_commissions",
    "associations_documents",
    "associations_funding",
    "associations_crm",
    "associations_volunteers",
    "associations_partners",
    "associations_rules",
    "associations_analytics",
    "associations_mobile",
)


class Command(SectorCommand):
    help = "Seed the modules and add-ons of the 27/12 lot with realistic data (entity 1)."

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument(
            "--associations-only",
            action="store_true",
            help="Seed only Associations and its add-ons.",
        )

    def handle(self, *args, entity: int = 1, **opts):
        from django.contrib.auth import get_user_model
        from django.utils import timezone

        from omni.core.models import Entity

        self.e = Entity.objects.get(pk=entity)
        self.u = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
        self.today = timezone.localdate()
        if opts.get("associations_only") and self.e.enabled_modules:
            from omni.core.activation import set_enabled_modules

            set_enabled_modules(
                actor=self.u,
                entity=self.e,
                modules=list(set(self.e.enabled_modules) | set(ASSOCIATION_ADDONS)),
            )
        for app, name in BLOCKS:
            if opts.get("associations_only") and name not in {"associations", "associations_extensions"}:
                continue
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
    # ── 146 Associations ─────────────────────────────────────────────────────────────────────
    def associations(self):
        if self.has("associations.Association"):
            return False

        import datetime as dt
        from decimal import Decimal as D

        from modules.associations import services as s
        from modules.associations.models import (
            Activity,
            Association,
            AidKind,
            AssociationType,
            Candidacy,
            CashEntry,
            DuesScale,
            DuesCall,
            Election,
            LegalFiling,
            Mandate,
            Meeting,
            MeetingAttendance,
            Member,
            MemberCategory,
            Office,
            Organ,
            Payment,
            Resolution,
            Remittance,
            Section,
            SolidarityRequest,
            Statute,
            TontineLink,
        )
        from modules.associations.workflows import (
            activity_flow,
            aid_flow,
            association_flow,
            call_flow,
            election_flow,
            filing_flow,
            meeting_flow,
            member_flow,
            payment_flow,
            statute_flow,
        )
        from django.apps import apps as django_apps
        from django.utils import timezone as dj_timezone

        types = {
            c: AssociationType.objects.get(entity=self.e, code=c)
            for c in ("quartier", "amicale", "ressortissants")
        }
        cat_active = MemberCategory.objects.get(entity=self.e, code="actif")
        cat_founder = MemberCategory.objects.get(entity=self.e, code="fondateur")
        cat_honorary = MemberCategory.objects.get(entity=self.e, code="honoraire")
        offices = {c: Office.objects.get(entity=self.e, code=c) for c in (
            "president", "sg", "tresorier", "commissaire",
        )}

        cdq = Association.objects.create(
            entity=self.e, code="CDQ-BONAM", name="Cadre de quartier Bonamoussadi",
            acronym="CDQ Bonamoussadi", type=types["quartier"], legal_form="declared",
            purpose="Développement, sécurité, salubrité et solidarité du quartier de Bonamoussadi.",
            founded_on=dt.date(2018, 3, 12), declared_on=dt.date(2018, 4, 3),
            receipt_number="RCP-2018-CQ-00418", authority="Préfecture du Wouri",
            headquarters="Mairie annexe de Douala 1er, Bonamoussadi", currency="XAF",
        )
        association_flow.run(cdq, "activate", actor=self.u)
        statute = Statute.objects.create(
            entity=self.e, association=cdq, kind="statutes", version="2026",
            text="Statuts adoptés pour l'organisation du quartier, les adhésions, la gouvernance, "
                 "les cotisations, les réunions, la solidarité et les projets communautaires.",
        )
        statute_flow.run(statute, "adopt", actor=self.u)

        root = Section.objects.create(
            entity=self.e, association=cdq, code="NAT", name="Bureau central",
            level="national", city="Douala", currency="XAF",
        )
        bloc_a = Section.objects.create(
            entity=self.e, association=cdq, parent=root, code="BLOC-A",
            name="Bloc A — Bonamoussadi nord", level="local", city="Douala",
            currency="XAF", remittance_rate=D("20"),
        )
        bloc_b = Section.objects.create(
            entity=self.e, association=cdq, parent=root, code="BLOC-B",
            name="Bloc B — Bonamoussadi sud", level="local", city="Douala",
            currency="XAF", remittance_rate=D("20"),
        )

        ag = Organ.objects.create(entity=self.e, association=cdq, kind="assembly", name="Assemblée générale")
        board = Organ.objects.create(
            entity=self.e, association=cdq, kind="board", name="Bureau exécutif",
            quorum_percent=D("50"),
        )
        audit = Organ.objects.create(
            entity=self.e, association=cdq, kind="audit", name="Commission aux comptes",
        )

        names = [
            ("Nadia Mbarga", "Enseignante", "Bloc A"),
            ("Paul Essomba", "Commerçant", "Bloc A"),
            ("Clarisse Ngo", "Infirmière", "Bloc A"),
            ("Roger Kamga", "Architecte", "Bloc A"),
            ("Alice Tchoungui", "Banquier", "Bloc B"),
            ("Samuel Fotso", "Informaticien", "Bloc B"),
            ("Estelle Minka", "Avocate", "Bloc B"),
            ("David Nkou", "Ingénieur", "Bloc B"),
            ("Sophie Bella", "Entrepreneur", "Bloc B"),
        ]
        members = []
        for i, (name, profession, section_name) in enumerate(names):
            contact = self.c(name)
            member = Member(
                entity=self.e, association=cdq,
                section=bloc_a if section_name == "Bloc A" else bloc_b,
                contact=contact,
                category=cat_founder if i == 0 else cat_active,
                applied_on=self.today - dt.timedelta(days=420 - i * 12),
                area="Bonamoussadi", block=f"Bloc {chr(65 + i % 2)}",
                street=f"Rue {i + 3}, Bonamoussadi",
                profession=profession,
            )
            s.validate_member(member)
            member.save()
            member = member_flow.run(member, "admit", actor=self.u)
            Member.objects.filter(pk=member.pk).update(
                admitted_on=self.today - dt.timedelta(days=400 - i * 10)
            )
            member.refresh_from_db()
            members.append(member)

        DuesScale.objects.create(
            entity=self.e, association=cdq, category=cat_active, period="yearly",
            amount=D("24000"), currency="XAF", valid_from=self.today.replace(month=1, day=1),
            created_by=self.u,
        )
        call = DuesCall.objects.create(
            entity=self.e, association=cdq, period="yearly",
            label=f"Cotisations annuelles {self.today.year}",
            period_start=self.today.replace(month=1, day=1),
            due_date=self.today + dt.timedelta(days=45),
            created_by=self.u,
        )
        call_flow.run(call, "issue", actor=self.u)
        paid_count = 0
        for line in call.lines.select_related("member").order_by("id"):
            if paid_count < 7:
                payment = Payment(
                    entity=self.e, member=line.member, line=line, association=cdq,
                    section=line.member.section, kind="dues",
                    date=self.today - dt.timedelta(days=paid_count * 3),
                    amount=line.amount, currency="XAF", method="mobile",
                    reference=f"OM{self.today.year}{paid_count + 100}", created_by=self.u,
                )
                s.validate_payment(payment)
                payment.save()
                payment_flow.run(payment, "cancel", actor=self.u) if False else None
            paid_count += 1

        Remittance.objects.create(
            entity=self.e, section=bloc_a, parent=root,
            period_start=self.today.replace(month=1, day=1),
            period_end=self.today.replace(month=12, day=31),
            base=D("168000"), rate=D("20"), amount=D("33600"),
            status="due", created_by=self.u,
        )

        if django_apps.is_installed("modules.tontines"):
            TontineLink.objects.create(
                entity=self.e, association=cdq, section=bloc_a,
                tontine_ref="TONT-DEMO-CDQ-001",
                label="Tontine solidarité Bonamoussadi",
                created_by=self.u,
            )

        meeting = Meeting.objects.create(
            entity=self.e, association=cdq, organ=ag, kind="ordinary",
            title=f"Assemblée générale ordinaire {self.today.year}",
            starts_at=dj_timezone.now() + dt.timedelta(days=30),
            place="Salle polyvalente de Bonamoussadi",
            agenda="1. Rapport moral\n2. Rapport financier\n3. Projet de salubrité\n4. Élections du bureau",
            created_by=self.u,
        )
        for member in members[:7]:
            MeetingAttendance.objects.create(
                entity=self.e, meeting=meeting, member=member, created_by=self.u,
            )
        meeting = meeting_flow.run(meeting, "convene", actor=self.u)
        meeting = meeting_flow.run(meeting, "open", actor=self.u)
        Resolution.objects.create(
            entity=self.e, meeting=meeting, order=1,
            title="Approbation du rapport moral", majority="simple",
            votes_for=6, votes_against=0, abstentions=1, created_by=self.u,
        )
        Resolution.objects.create(
            entity=self.e, meeting=meeting, order=2,
            title="Campagne annuelle de salubrité", majority="simple",
            votes_for=7, votes_against=0, abstentions=0, created_by=self.u,
        )
        meeting.minutes = "Assemblée tenue à Bonamoussadi. Les deux résolutions ont été approuvées."
        meeting.save()
        meeting = meeting_flow.run(meeting, "close", actor=self.u)

        election = Election.objects.create(
            entity=self.e, association=cdq, organ=board,
            title=f"Élection du bureau exécutif {self.today.year}",
            date=self.today - dt.timedelta(days=20), created_by=self.u,
        )
        Candidacy.objects.create(
            entity=self.e, election=election, office=offices["president"],
            member=members[0], votes=6, created_by=self.u,
        )
        Candidacy.objects.create(
            entity=self.e, election=election, office=offices["sg"],
            member=members[1], votes=5, created_by=self.u,
        )
        Candidacy.objects.create(
            entity=self.e, election=election, office=offices["tresorier"],
            member=members[2], votes=7, created_by=self.u,
        )
        Candidacy.objects.create(
            entity=self.e, election=election, office=offices["commissaire"],
            member=members[5], votes=4, created_by=self.u,
        )
        election = election_flow.run(election, "start_vote", actor=self.u)
        election = election_flow.run(election, "proclaim", actor=self.u)

        aid_kind = AidKind.objects.get(entity=self.e, code="maladie")
        aid = SolidarityRequest.objects.create(
            entity=self.e, member=members[3], kind=aid_kind,
            event_date=self.today - dt.timedelta(days=12),
            beneficiary=members[3].contact.name,
            description="Prise en charge partielle des frais d'hospitalisation.",
            created_by=self.u,
        )
        aid = aid_flow.run(aid, "approve", actor=self.u, data={"amount": D("30000")})
        aid = aid_flow.run(aid, "pay", actor=self.u)

        activity = Activity.objects.create(
            entity=self.e, association=cdq, section=bloc_a, kind="project",
            title="Opération quartier propre",
            description="Salubrité des rues, collecte des déchets et sensibilisation des ménages.",
            place="Bonamoussadi", start=self.today - dt.timedelta(days=25),
            end=self.today - dt.timedelta(days=20), budget=D("750000"),
            participants=42, created_by=self.u,
        )
        activity = activity_flow.run(activity, "start", actor=self.u)
        activity = activity_flow.run(activity, "finish", actor=self.u)
        CashEntry.objects.create(
            entity=self.e, association=cdq, section=bloc_a,
            date=self.today - dt.timedelta(days=22), kind="expense",
            category="Matériel", label="Gants, sacs et équipements de salubrité",
            amount=D("180000"), currency="XAF", activity=activity, created_by=self.u,
        )

        filing = LegalFiling.objects.create(
            entity=self.e, association=cdq, kind="annual_report",
            authority="Préfecture du Wouri",
            due_on=self.today + dt.timedelta(days=60),
            notes="Rapport moral et financier annuel à déposer.",
            created_by=self.u,
        )
        filing_flow.run(filing, "file", actor=self.u)

        alumni = Association.objects.create(
            entity=self.e, code="AMICALE-IAI", name="Amicale des anciens de l'IAI",
            acronym="AIAI", type=types["amicale"], legal_form="declared",
            purpose="Entraide, réseautage professionnel et soutien aux promotions.",
            founded_on=dt.date(2012, 6, 8), declared_on=dt.date(2012, 7, 14),
            receipt_number="RCP-2012-IAI-012", authority="Préfecture du Wouri",
            headquarters="Douala, campus de l'IAI", currency="XAF",
        )
        association_flow.run(alumni, "activate", actor=self.u)
        alumni_section = Section.objects.create(
            entity=self.e, association=alumni, code="DOUALA",
            name="Section de Douala", level="local", city="Douala", currency="XAF",
        )
        for i, name in enumerate(("Alice Ngono", "Bruno Etoa", "Carine Ayissi", "Didier Nse"), 1):
            member = Member(
                entity=self.e, association=alumni, section=alumni_section,
                contact=self.c(name), category=cat_honorary if i == 4 else cat_active,
                applied_on=self.today - dt.timedelta(days=300 - i * 20),
            )
            s.validate_member(member)
            member.save()
            member = member_flow.run(member, "admit", actor=self.u)
            Member.objects.filter(pk=member.pk).update(
                admitted_on=self.today - dt.timedelta(days=280 - i * 20)
            )

        return True

    # ── Extensions Associations ───────────────────────────────────────────────────────────
    def _demo_ballot(self, association, organ) -> bool:
        """An online ballot open to the members of the demo association, to try the vote in the portal."""
        from django.utils import timezone

        from addons.associations_elections.models import OnlineBallot
        from addons.associations_elections.workflows import ballot_flow
        from modules.associations.models import Candidacy, Election, Member, Office
        from modules.associations.workflows import election_flow

        title = "Élection du commissaire aux comptes 2027"
        members = Member.objects.filter(association=association, status="active").order_by("pk")
        candidates = list(members.exclude(contact__name="Nadia Mbarga")[:2]) or list(members[:1])
        if not candidates or Election.objects.filter(association=association, title=title).exists():
            return False
        election = Election.objects.create(entity=self.e, association=association, organ=organ, title=title,
                                           date=self.today + dt.timedelta(days=30), created_by=self.u)
        for member in candidates:
            Candidacy.objects.create(entity=self.e, election=election, member=member, created_by=self.u,
                                     office=Office.objects.get(entity=self.e, code="commissaire"))
        election_flow.run(election, "start_vote", actor=self.u)
        ballot = OnlineBallot.objects.create(
            entity=self.e, election=election, starts_at=timezone.now(),
            ends_at=timezone.now() + dt.timedelta(days=30), secret=True, two_factor=False, created_by=self.u)
        ballot_flow.run(ballot, "open", actor=self.u)
        return True

    def associations_extensions(self):
        from django.apps import apps as django_apps
        from django.utils import timezone

        from modules.associations.models import (
            Activity,
            Association,
            AidKind,
            DuesCall,
            DuesScale,
            Election,
            Meeting,
            Member,
            Organ,
            SolidarityRequest,
        )
        from modules.associations.services import guard_issue_call, validate_aid
        from modules.associations.workflows import aid_flow, call_flow

        association = Association.objects.filter(entity=self.e, code="CDQ-BONAM").first()
        member = None
        if association:
            member = Member.objects.filter(
                entity=self.e, association=association, contact__name="Nadia Mbarga"
            ).first() or Member.objects.filter(entity=self.e, association=association).first()
        if association is None:
            return False
        election = Election.objects.filter(entity=self.e, association=association).first()
        done = False

        if member and member.category.pays_dues:
            DuesScale.objects.get_or_create(
                entity=self.e,
                association=association,
                category=member.category,
                section=None,
                period="yearly",
                valid_from=self.today.replace(month=1, day=1),
                defaults={
                    "amount": D("12000"),
                    "currency": association.currency,
                    "created_by": self.u,
                },
            )
            call_label = f"Cotisations annuelles {self.today.year}"
            dues_call = DuesCall.objects.filter(
                entity=self.e, association=association, label=call_label
            ).first()
            if dues_call is None:
                dues_call = DuesCall.objects.create(
                    entity=self.e,
                    association=association,
                    section=member.section,
                    period="yearly",
                    label=call_label,
                    period_start=self.today.replace(month=1, day=1),
                    due_date=self.today + dt.timedelta(days=45),
                    created_by=self.u,
                )
                dues_call = call_flow.run(dues_call, "issue", actor=self.u)
                done = True
            elif dues_call.status == DuesCall.Status.ISSUED:
                lines_before = dues_call.lines.count()
                guard_issue_call(dues_call, self.u, {})
                dues_call.refresh_from_db(fields=["expected"])
                dues_call.save(update_fields=["expected", "updated_at"])
                done |= dues_call.lines.count() > lines_before

        if member and member.admitted_on:
            aid_kind = AidKind.objects.filter(entity=self.e, code="maladie").first()
            aid_date = self.today - dt.timedelta(days=14)
            if aid_kind and not SolidarityRequest.objects.filter(
                entity=self.e, member=member, kind=aid_kind, event_date=aid_date
            ).exists():
                aid = SolidarityRequest(
                    entity=self.e,
                    member=member,
                    kind=aid_kind,
                    event_date=aid_date,
                    beneficiary=member.contact.name,
                    description="Demande de démonstration à suivre dans le portail adhérent.",
                    created_by=self.u,
                )
                validate_aid(aid)
                aid.save()
                done = True

        if django_apps.is_installed("addons.associations_party"):
            from addons.associations_party.defaults import install as install_party_defaults
            from addons.associations_party.models import PartyMandate, PartyRepresentation, RepresentationLevel
            from addons.associations_party.services import validate_representation
            from modules.associations.models import AssociationType, MemberCategory
            from modules.associations.workflows import association_flow, member_flow

            install_party_defaults(self.e)
            party_type = AssociationType.objects.get(entity=self.e, code="parti")
            party, party_created = Association.objects.get_or_create(
                entity=self.e,
                code="PARTI-DEMO",
                defaults={
                    "name": "Parti du renouveau citoyen",
                    "acronym": "PRC",
                    "type": party_type,
                    "legal_form": "party",
                    "purpose": "Mobilisation citoyenne, participation démocratique et développement local.",
                    "founded_on": self.today - dt.timedelta(days=365 * 8),
                    "declared_on": self.today - dt.timedelta(days=365 * 8 - 30),
                    "receipt_number": "DEMO-PARTI-2018-001",
                    "authority": "Préfecture du Wouri",
                    "headquarters": "Douala",
                    "currency": "XAF",
                    "created_by": self.u,
                },
            )
            done |= party_created
            if party.status != "active":
                party = association_flow.run(party, "activate", actor=self.u)
                done = True

            party_member = Member.objects.filter(
                entity=self.e, association=party, contact__name="Aïcha Ebongue"
            ).first()
            if party_member is None:
                party_member = Member(
                    entity=self.e,
                    association=party,
                    contact=self.c("Aïcha Ebongue"),
                    category=MemberCategory.objects.get(entity=self.e, code="militant"),
                    applied_on=self.today - dt.timedelta(days=180),
                    created_by=self.u,
                )
                from modules.associations import services as association_services

                association_services.validate_member(party_member)
                party_member.save()
                party_member = member_flow.run(party_member, "admit", actor=self.u)
                done = True

            levels = {
                code: RepresentationLevel.objects.get(entity=self.e, code=code)
                for code in ("national", "regional", "base", "cell")
            }

            def representation(code, name, level, parent=None, city="", constituency=""):
                rep = PartyRepresentation.objects.filter(
                    entity=self.e, association=party, code=code
                ).first()
                if rep:
                    return rep
                rep = PartyRepresentation(
                    entity=self.e,
                    association=party,
                    parent=parent,
                    level=levels[level],
                    code=code,
                    name=name,
                    country="CM",
                    city=city,
                    constituency=constituency,
                    created_by=self.u,
                )
                validate_representation(rep)
                rep.save()
                nonlocal done
                done = True
                return rep

            national = representation("NAT", "Comité national", "national", city="Douala")
            littoral = representation(
                "LITTORAL", "Comité régional du Littoral", "regional", parent=national,
                city="Douala", constituency="Région du Littoral",
            )
            base = representation(
                "BASE-BONAM", "Comité de base de Bonamoussadi", "base", parent=littoral,
                city="Douala", constituency="Wouri",
            )
            representation(
                "CELL-BONAM-1", "Cellule Bonamoussadi 1", "cell", parent=base,
                city="Douala", constituency="Bonamoussadi",
            )
            if not PartyMandate.objects.filter(
                entity=self.e, representation=national, member=party_member, role="Secrétaire national"
            ).exists():
                PartyMandate.objects.create(
                    entity=self.e,
                    representation=national,
                    member=party_member,
                    role="Secrétaire national",
                    start=self.today - dt.timedelta(days=30),
                    created_by=self.u,
                )
                done = True

            if django_apps.is_installed("addons.associations_party_forum"):
                from addons.associations_party_forum.models import PartyForumTopic
                from addons.associations_party_forum.services import create_topic

                title = "Priorités du comité régional du Littoral"
                if not PartyForumTopic.objects.filter(
                    entity=self.e, association=party, title=title
                ).exists():
                    create_topic(
                        actor=self.u,
                        entity_id=self.e.pk,
                        party=party,
                        representation=littoral,
                        title=title,
                        body="Propositions pour la concertation citoyenne et les prochaines actions locales.",
                    )
                    done = True

        if django_apps.is_installed("addons.associations_projects"):
            from addons.associations_projects.models import AssociationProject
            from modules.projects.services import project as project_services
            from modules.projects.models import Project

            project_name = "Réhabilitation du centre communautaire"
            project = Project.objects.filter(entity=self.e, name=project_name).first()
            if project is None:
                project = project_services.create_project(
                    actor=self.u,
                    entity_id=self.e.pk,
                    name=project_name,
                    description="Rénover la salle communautaire et améliorer son accessibilité.",
                    start_date=self.today,
                    end_date=self.today + dt.timedelta(days=90),
                    budget_amount="2500000",
                    currency="XAF",
                )
                done = True
            _link, linked = AssociationProject.objects.get_or_create(
                entity=self.e,
                association=association,
                project=project,
                defaults={
                    "section": member.section if member else None,
                    "role": "Porteur associatif",
                    "notes": "Projet de démonstration du quartier.",
                },
            )
            done |= linked

        if django_apps.is_installed("addons.associations_tasks"):
            from addons.associations_tasks.models import AssociationTask
            from modules.tasks.services import task as task_services
            from modules.tasks.models import Task

            task_title = "Préparer la prochaine journée de salubrité"
            task = Task.objects.filter(entity=self.e, title=task_title).first()
            if task is None:
                task = task_services.create_task(
                    actor=self.u,
                    entity_id=self.e.pk,
                    title=task_title,
                    description="Confirmer les bénévoles, le matériel et le point de rassemblement.",
                    priority="high",
                    due_on=self.today + dt.timedelta(days=14),
                    system=True,
                )
                done = True
            _link, linked = AssociationTask.objects.get_or_create(
                entity=self.e,
                association=association,
                task=task,
                defaults={
                    "section": member.section if member else None,
                    "role": "Coordination",
                    "notes": "Tâche liée à l'activité de salubrité.",
                },
            )
            done |= linked

        if member:
            activity_title = "Préparer la journée communautaire de Bonamoussadi"
            if not Activity.objects.filter(
                entity=self.e, association=association, title=activity_title
            ).exists():
                Activity.objects.create(
                    entity=self.e,
                    association=association,
                    section=member.section,
                    kind=Activity.Kind.EVENT,
                    title=activity_title,
                    description="Rendez-vous des adhérents pour organiser les actions du quartier.",
                    place="Salle polyvalente de Bonamoussadi",
                    start=self.today + dt.timedelta(days=7),
                    end=self.today + dt.timedelta(days=7),
                    created_by=self.u,
                )
                done = True

            organ = Organ.objects.filter(
                entity=self.e, association=association, kind="assembly"
            ).first()
            if organ is None:
                organ = Organ.objects.create(
                    entity=self.e,
                    association=association,
                    kind="assembly",
                    name="Assemblée générale",
                    created_by=self.u,
                )
            meeting_title = "Réunion des adhérents de Bonamoussadi"
            if not Meeting.objects.filter(
                entity=self.e, association=association, title=meeting_title
            ).exists():
                Meeting.objects.create(
                    entity=self.e,
                    association=association,
                    organ=organ,
                    kind=Meeting.Kind.ORDINARY,
                    title=meeting_title,
                    starts_at=timezone.now() + dt.timedelta(days=14),
                    place="Salle polyvalente de Bonamoussadi",
                    agenda="Préparation de la journée communautaire et échanges entre adhérents.",
                    created_by=self.u,
                )
                done = True

        if django_apps.is_installed("addons.member_cards") and member:
            from addons.member_cards import services as card_services
            from addons.member_cards.defaults import install as install_card_defaults
            from addons.member_cards.models import Card

            install_card_defaults(self.e)
            template = self.m("member_cards.CardTemplate").objects.get(
                entity=self.e, code="association"
            )
            has_valid_card = Card.objects.filter(
                entity=self.e,
                template=template,
                record_ref=str(member.pk),
                status=Card.Status.ISSUED,
            ).exists()
            if not has_valid_card:
                card_services.issue(template=template, record_ref=member.pk, actor=self.u)
                done = True

        if django_apps.is_installed("addons.associations_portal"):
            from django.contrib.auth import get_user_model

            from addons.associations_portal.models import PortalAccount
            from addons.associations_portal.services import validate_account

            if member:
                demo_email = "nadia.mbarga@example.test"
                demo_user, user_created = get_user_model().objects.get_or_create(
                    username="nadia.demo",
                    defaults={
                        "email": demo_email,
                        "first_name": "Nadia",
                        "last_name": "Mbarga",
                        "is_active": True,
                    },
                )
                if user_created:
                    demo_user.set_password("omni-demo")
                    demo_user.save(update_fields=["password"])
                    done = True
                elif demo_user.email != demo_email or not demo_user.is_active:
                    raise ValueError(
                        "The reserved demo account 'nadia.demo' exists with conflicting details."
                    )

                account, account_created = PortalAccount.objects.get_or_create(
                    entity=self.e,
                    member=member,
                    defaults={"email": demo_email, "created_by": self.u},
                )
                if account.user_id not in (None, demo_user.pk):
                    raise ValueError(
                        f"Portal account for {member} is already linked to another user."
                    )
                if (
                    account_created
                    or account.user_id != demo_user.pk
                    or account.email != demo_email
                    or account.status != "active"
                ):
                    account.user = demo_user
                    validate_account(account)
                    account.last_login = None
                    account.save()
                    done = True

        if django_apps.is_installed("addons.associations_elections") and election:
            done = self._demo_ballot(association, election.organ) or done

        if django_apps.is_installed("addons.associations_forum"):
            from addons.associations_forum.models import ForumTopic
            if not ForumTopic.objects.filter(entity=self.e, association=association, title="Projet de salubrité").exists():
                ForumTopic.objects.create(
                    entity=self.e, association=association, title="Projet de salubrité",
                    body="Échangez vos propositions sur les prochaines journées de salubrité.",
                    pinned=True, status="open", created_by=self.u,
                )
                done = True

        if django_apps.is_installed("addons.associations_commissions"):
            from addons.associations_commissions.models import Commission, CommissionMember
            commission, commission_created = Commission.objects.get_or_create(
                entity=self.e, association=association, name="Commission environnement",
                defaults={"starts_on": self.today, "mandate": "Salubrité, environnement et sécurité du quartier",
                          "active": True, "created_by": self.u},
            )
            done |= commission_created
            if member and not CommissionMember.objects.filter(entity=self.e, commission=commission, member=member).exists():
                CommissionMember.objects.create(
                    entity=self.e, commission=commission, member=member,
                    role="Présidente", active=True, created_by=self.u,
                )
                done = True

        if django_apps.is_installed("addons.associations_documents"):
            from addons.associations_documents.models import AssociationDocument
            if not AssociationDocument.objects.filter(entity=self.e, association=association, title="Règlement intérieur").exists():
                AssociationDocument.objects.create(
                    entity=self.e, association=association, kind="statute",
                    title="Règlement intérieur", version="2026", public=True,
                    approved=True, created_by=self.u,
                )
                done = True

        if django_apps.is_installed("addons.associations_funding"):
            from addons.associations_funding.models import FundingCampaign, Donation
            campaign, _ = FundingCampaign.objects.get_or_create(
                entity=self.e, association=association, title="Fond de construction communautaire",
                defaults={"goal": D("5000000"), "collected": D("1750000"), "currency": "XAF",
                          "starts_on": self.today - dt.timedelta(days=30),
                          "ends_on": self.today + dt.timedelta(days=90), "status": "running",
                          "created_by": self.u},
            )
            if not Donation.objects.filter(entity=self.e, campaign=campaign).exists():
                Donation.objects.create(
                    entity=self.e, campaign=campaign, donor_name="Boutique Mbarga",
                    amount=D("500000"), currency="XAF",
                    donated_on=self.today - dt.timedelta(days=10),
                    method="mobile", status="recorded", receipt_number="DON-2026-001",
                    created_by=self.u,
                )
                done = True

        if django_apps.is_installed("addons.associations_crm"):
            from addons.associations_crm.models import MemberInteraction
            if member and not MemberInteraction.objects.filter(entity=self.e, member=member).exists():
                MemberInteraction.objects.create(
                    entity=self.e, member=member, kind="call",
                    subject="Confirmation de participation",
                    outcome="Engagé",
                    note="Adhérent disponible pour la prochaine campagne de quartier.",
                    next_action_on=self.today + dt.timedelta(days=7),
                    created_by=self.u,
                )
                done = True

        if django_apps.is_installed("addons.associations_volunteers"):
            from addons.associations_volunteers.models import Volunteer, VolunteerMission
            if member and not Volunteer.objects.filter(entity=self.e, member=member).exists():
                Volunteer.objects.create(
                    entity=self.e, member=member,
                    skills=["animation", "logistique", "communication"],
                    availability="Samedis et jours fériés", active=True, created_by=self.u,
                )
            if not VolunteerMission.objects.filter(entity=self.e, association=association).exists():
                VolunteerMission.objects.create(
                    entity=self.e, association=association,
                    title="Grande journée de salubrité",
                    place="Bonamoussadi", starts_on=self.today + dt.timedelta(days=15),
                    ends_on=self.today + dt.timedelta(days=15),
                    seats=40, status="open", created_by=self.u,
                )
                done = True

        if django_apps.is_installed("addons.associations_partners"):
            from addons.associations_partners.models import Partner
            partner_contact = self.c("Entreprise partenaire Bonamoussadi")
            if not Partner.objects.filter(entity=self.e, association=association, contact=partner_contact).exists():
                Partner.objects.create(
                    entity=self.e, association=association, contact=partner_contact,
                    kind="sponsor", commitment="Fourniture de matériels de salubrité",
                    contribution=D("300000"), active=True, created_by=self.u,
                )
                done = True

        if django_apps.is_installed("addons.associations_rules"):
            from addons.associations_rules.models import LocalRuleSet
            if not LocalRuleSet.objects.filter(entity=self.e, country="CM").exists():
                LocalRuleSet.objects.create(
                    entity=self.e, country="CM",
                    legal_reference="Lois camerounaises 90/053 et 90/056",
                    notice_days=15, max_proxies=1, membership_currency="XAF",
                    active=True, created_by=self.u,
                )
                done = True

        if django_apps.is_installed("addons.associations_analytics"):
            from addons.associations_analytics.models import AssociationMetric
            period = self.today.strftime("%Y-%m")
            _metric, metric_created = AssociationMetric.objects.update_or_create(
                entity=self.e, association=association, period=period,
                defaults={
                    "member_count": association.members.filter(status="active").count(),
                    "dues_up_to_date": 7,
                    "meeting_participation": D("78.50"),
                    "solidarity_paid": D("30000"),
                    "project_spent": D("180000"),
                    "created_by": self.u,
                },
            )
            done |= metric_created

        if django_apps.is_installed("addons.associations_mobile") and member:
            from addons.associations_mobile.models import MobileRegistration
            if not MobileRegistration.objects.filter(entity=self.e, member=member).exists():
                MobileRegistration.objects.create(
                    entity=self.e, member=member, platform="android",
                    push_token="DEMO-TOKEN-ANDROID", enabled=True,
                    last_seen=timezone.now(), created_by=self.u,
                )
                done = True

        return done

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
