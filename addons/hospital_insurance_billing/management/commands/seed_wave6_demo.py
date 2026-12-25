"""Demo data for the wave 6 add-ons (Gantt, barcodes, employee self-service, CNPS/DIPE, DSF, full-text search,
hospital reception and insurer claims). Idempotent: run it again, nothing is duplicated."""

import datetime as dt
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

ADDONS = [
    "projects_gantt",
    "stock_barcode",
    "hr_self_service",
    "payroll_cm_declarations",
    "accounting_dsf_cm",
    "archives_fulltext",
    "hospital_appointments",
    "hospital_insurance_billing",
]
PARENTS = ["projects", "tasks", "hospital", "appointments", "sales"]
D = dt.date


class Command(BaseCommand):
    help = "Fill the demo entity with data for the wave 6 add-ons."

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
        for step in (
            self.gantt,
            self.barcodes,
            self.self_service,
            self.declarations,
            self.dsf,
            self.fulltext,
            self.hospital,
        ):
            try:
                with transaction.atomic():
                    out[step.__name__] = step(ent, root)
            except (ValidationError, LookupError, ValueError) as e:
                out[step.__name__] = f"ignoré : {e}"
        for k, v in out.items():
            self.stdout.write(f"{k}: {v}")

    def gantt(self, ent, root):
        from addons.projects_gantt import services as g
        from modules.projects.models import Project
        from modules.projects.services import project as svc

        p = Project.objects.filter(entity=ent, name="Réhabilitation du marché central").first()
        if p is None:
            p = svc.create_project(
                actor=root,
                entity_id=ent.pk,
                name="Réhabilitation du marché central",
                start_date=D(2027, 1, 4),
                end_date=D(2027, 4, 30),
                budget_amount="85000000",
            )
        plan = [
            ("Études et relevés", 0, 14, 100),
            ("Appel d'offres", 15, 35, 60),
            ("Démolition des hangars", 36, 50, 0),
            ("Gros œuvre", 51, 95, 0),
            ("Électricité et eau", 80, 105, 0),
            ("Réception des travaux", 110, 112, 0),
        ]
        links = {t.task.title: t for t in p.tasks.select_related("task")} if hasattr(p, "tasks") else {}
        if not links:
            from modules.projects.models import ProjectTask

            links = {t.task.title: t for t in ProjectTask.objects.filter(project=p).select_related("task")}
        for title, a, b, prog in plan:
            if title not in links:
                links[title] = svc.create_task(project=p, actor=root, title=title)
            g.set_schedule(
                actor=root,
                link=links[title],
                start_on=D(2027, 1, 4) + dt.timedelta(days=a),
                end_on=D(2027, 1, 4) + dt.timedelta(days=b),
                progress=prog,
            )
        titles = [t for t, *_ in plan]
        n = 0
        for x, y in zip(titles, titles[1:], strict=False):
            try:
                g.add_dependency(actor=root, predecessor=links[x], successor=links[y])
                n += 1
            except ValidationError:
                pass  # already linked
        return f"projet {p.code or p.pk}, {len(plan)} tâches, {n} nouveaux liens"

    def barcodes(self, ent, root):
        from addons.stock_barcode import services as b

        return f"{len(b.assign_codes(actor=root, entity=ent))} codes attribués"

    def self_service(self, ent, root):
        from addons.hr_self_service.models import ChangeRequest
        from modules.hr.models import Employee

        n = 0
        for e, field, value, note in [
            (0, "phone", "+237 699 12 34 56", "Nouveau numéro"),
            (1, "address", "Bonapriso, rue des Cocotiers, Douala", "Déménagement"),
            (2, "mobile_money", "+237 677 98 76 54", "Pour le versement du salaire"),
        ]:
            emp = Employee.objects.filter(entity=ent).order_by("pk")[e : e + 1].first()
            if emp and not ChangeRequest.objects.filter(employee=emp, field=field).exists():
                ChangeRequest.objects.create(
                    entity=ent,
                    employee=emp,
                    field=field,
                    new_value=value,
                    note=note,
                    old_value=str(getattr(emp, field) or ""),
                )
                n += 1
        return f"{n} demandes en attente"

    def declarations(self, ent, root):
        from addons.payroll_cm_declarations import services as pd
        from modules.payroll import defaults
        from modules.payroll.models import PayPeriod
        from modules.payroll.services.declarations import build_all

        defaults.install(ent.pk)
        made = []
        for per in PayPeriod.objects.filter(entity=ent, status="closed"):
            made += build_all(per)
        board = pd.board(ent.pk, timezone.localdate().year)
        return f"{len(made)} déclarations, {board['late']} en retard"

    def dsf(self, ent, root):
        from addons.accounting_dsf_cm import services as dsf
        from modules.accounting.models import FiscalYear

        fy = FiscalYear.objects.filter(entity=ent).order_by("-start").first()
        if fy is None:
            raise LookupError("aucun exercice")
        if dsf.package(fy).state == "draft":
            dsf.set_identity(
                actor=root,
                fy=fy,
                data={
                    "niu": "M012600001234A",
                    "rccm": "RC/DLA/2026/B/0001",
                    "activity": "Administration communale",
                    "tax_centre": "CIME Douala",
                    "regime": "réel",
                },
            )
        v = dsf.view(fy)
        return f"exercice {fy.name} : {sum(c['ok'] for c in v['checks'])}/{len(v['checks'])} contrôles"

    def fulltext(self, ent, root):
        from addons.archives_fulltext import services as ft

        ft.reindex(ent.pk)
        st = ft.stats(ent.pk)
        return f"{st['by_state'].get('ok', 0)} lus sur {st['documents']}"

    def hospital(self, ent, root):
        from addons.hospital_appointments import services as ha
        from addons.hospital_insurance_billing import services as hib
        from addons.hospital_insurance_billing.models import Claim
        from modules.appointments.models import Appointment
        from modules.contacts.models import Contact
        from modules.hospital import defaults
        from modules.hospital.models import Encounter, MedicalAct, Patient
        from modules.hospital.workflows import encounter_flow
        from omni.vertical import assign_number

        defaults.install(ent)
        insurer, _c = Contact.objects.get_or_create(
            entity=ent, name="Mutuelle Santé du Littoral", defaults={"kind": "organization"}
        )
        appts = list(Appointment.objects.filter(entity=ent).select_related("contact").order_by("start")[:4])
        pats = []
        for i, a in enumerate(appts):
            p = Patient.objects.filter(entity=ent, contact=a.contact).first()
            if p is None:
                p = Patient(
                    entity=ent,
                    contact=a.contact,
                    birth_date=D(1980 + i * 6, 3, 12),
                    sex="f" if i % 2 else "m",
                    insurer=insurer if i < 3 else None,
                    coverage_percent=Decimal("80") if i < 3 else Decimal(0),
                    policy_number=f"MSL-{2026_000 + i}" if i < 3 else "",
                )
                assign_number(p, module="hospital", setting="numbering.patient_pattern", name="patient")
                p.save()
            pats.append(p)
        checked = 0
        for a in appts[:2]:
            if a.state in ("booked", "confirmed") and not hasattr(a, "visit"):
                try:
                    ha.check_in(actor=root, appointment=a)
                    checked += 1
                except ValidationError:
                    pass
        billed = 0
        for i, p in enumerate(pats[:3]):
            if Encounter.objects.filter(entity=ent, patient=p, reason="Bilan de santé annuel").exists():
                continue
            e = Encounter(
                entity=ent,
                patient=p,
                date=timezone.localdate() - dt.timedelta(days=10 - i),
                reason="Bilan de santé annuel",
                diagnosis="Bilan normal",
                icd10="Z00.0",
            )
            assign_number(e, module="hospital", setting="numbering.encounter_pattern", name="encounter", on=e.date)
            e.save()
            MedicalAct.objects.create(
                entity=ent,
                encounter=e,
                kind="exam",
                description="Numération formule sanguine",
                date=e.date,
                unit_price=Decimal("8000"),
            )
            e = encounter_flow.run(e, "close", actor=root)
            encounter_flow.run(e, "bill", actor=root)
            billed += 1
        claims = Claim.objects.filter(entity=ent).count()
        if not claims and hib.pending_by_insurer(ent.pk):
            c = hib.create(actor=root, entity_id=ent.pk, insurer_id=insurer.pk)
            hib.submit(actor=root, claim=c)
            claims = 1
        return f"{len(pats)} patients, {checked} accueillis, {billed} facturés, {claims} bordereau(x)"
