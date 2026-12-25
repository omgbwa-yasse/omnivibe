"""Demo data for the business modules that have no seeder of their own (HR, recruitment, legal, field
service, quality, maintenance, helpdesk, fleet, internal audit, privacy…).

    python manage.py seed_business_demo [--entity "Mairie de Douala 1er"] [--user admin]

Run after seed_correspondence_demo. Every record goes through the public REST API (same validation,
rights and events as the web interface), so no module imports another. Each module first gets its
default reference data (defaults.install). Idempotent: a module whose list already holds records is
skipped. Modules that are not enabled are skipped too.
"""

from __future__ import annotations

import datetime as dt
import inspect
import json
from importlib import import_module, util
from typing import Any

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.test import Client
from django.utils import timezone

from omni.core.models import Entity

API = "/api/v1"


class Api:
    """Thin JSON client over the real URL configuration, logged in as the demo user."""

    def __init__(self, user, out):
        self.client = Client(SERVER_NAME="localhost")
        self.client.force_login(user)
        self.out = out
        self.errors = 0

    def call(self, method: str, path: str, body: dict | None = None) -> Any:
        fn = getattr(self.client, method.lower())
        res = (
            fn(f"{API}{path}", data=json.dumps(body or {}), content_type="application/json")
            if method != "GET"
            else fn(f"{API}{path}")
        )
        data = res.json() if res.content and res["Content-Type"].startswith("application/json") else None
        if res.status_code >= 400:
            self.errors += 1
            self.out.write(f"  ! {method} {path} -> {res.status_code} {json.dumps(data, ensure_ascii=False)[:300]}")
            return None
        return data

    def upload(self, path: str, fields: dict, name: str = "piece.pdf") -> Any:
        """Multipart POST with a small, valid PDF as `file`, for the endpoints that store a document."""
        from django.core.files.uploadedfile import SimpleUploadedFile

        pdf = (
            b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj "
            b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"
        )
        res = self.client.post(
            f"{API}{path}", data={**fields, "file": SimpleUploadedFile(name, pdf, "application/pdf")}
        )
        if res.status_code >= 400:
            self.errors += 1
            self.out.write(f"  ! UPLOAD {path} -> {res.status_code} {res.content[:300]!r}")
            return None
        return res.json()

    def get(self, path: str) -> Any:
        return self.call("GET", path)

    def post(self, path: str, body: dict | None = None) -> Any:
        return self.call("POST", path, body)

    def rows(self, path: str) -> list[dict]:
        data = self.get(path)
        if isinstance(data, dict):
            return data.get("data") or data.get("results") or []
        return data or []

    def empty(self, path: str) -> bool:
        data = self.get(path)
        if data is None:
            return False
        if isinstance(data, dict):
            return not (data.get("total") or data.get("count") or data.get("data") or data.get("results"))
        return not data


def first(rows: list[dict], **match) -> dict | None:
    for r in rows:
        if all(str(r.get(k)) == str(v) for k, v in match.items()):
            return r
    return rows[0] if rows else None


class Command(BaseCommand):
    help = "Create demo records for the business modules through the REST API (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", default="Mairie de Douala 1er")
        parser.add_argument("--user", default="admin")

    def handle(self, *args, entity: str, user: str, **opts):
        self.entity = Entity.objects.filter(name=entity).first()
        if self.entity is None:
            raise CommandError(f"Entity “{entity}” not found. Run seed_correspondence_demo first.")
        actor = get_user_model().objects.filter(username=user).first()
        if actor is None:
            raise CommandError(f"User “{user}” not found.")
        self.api = Api(actor, self.stdout)
        other = get_user_model().objects.filter(username="maire").exclude(pk=actor.pk).first() or actor
        self.grant_mayor()
        self.second = Api(other, self.stdout)  # for the steps that need a second person (separation of duties)
        self.e = self.entity.id
        self.today = timezone.localdate()
        self.loaded = loaded = {a.label for a in apps.get_app_configs()}
        for name in SEEDERS:
            if name in GROUPS:                       # several modules: the group seeder checks each one
                getattr(self, f"seed_{name}")()
                continue
            if f"omni_{name}" not in loaded:
                self.stdout.write(f"{name}: not enabled, skipped")
                continue
            self.install_defaults(name)
            getattr(self, f"seed_{name}")()
        self.stdout.write(self.style.SUCCESS(f"Done ({self.api.errors} API errors)."))

    # helpers ------------------------------------------------------------------------------------
    def install_defaults(self, label: str) -> None:
        app = apps.get_app_config(f"omni_{label}")
        if not util.find_spec(f"{app.name}.defaults"):
            return
        install = import_module(f"{app.name}.defaults").install
        param = next(iter(inspect.signature(install).parameters), "entity")
        install(self.e if param == "entity_id" else self.entity)

    def grant_mayor(self) -> None:
        """Demo rights: the mayor's poste approves recruitment requisitions (the second signature of RG02)."""
        from omni.core.models import Grant, Position

        for position in Position.objects.filter(unit__entity=self.entity, title="Maire"):
            for perm in ("recruitment.approve_requisition", "budgets.view_budgets", "budgets.vote"):
                Grant.objects.get_or_create(position=position, permission=perm, scope="entity", deny=False)

    def unit(self, hint: str = "") -> int | None:
        from omni.core.models import Unit

        units = Unit.objects.filter(entity=self.entity).order_by("id")
        match = units.filter(name__icontains=hint).first() if hint else None
        return (match or units.first()).id if units.exists() else None

    def day(self, n: int) -> str:
        return (self.today + dt.timedelta(days=n)).isoformat()

    def skip(self, label: str, path: str) -> bool:
        if not self.api.empty(path):
            self.stdout.write(f"{label}: data already present, skipped")
            return True
        self.stdout.write(f"{label}: seeding")
        return False

    # modules ------------------------------------------------------------------------------------
    def seed_hr(self) -> None:
        self.stdout.write("hr: seeding (missing parts only)")
        e = self.e
        ref = lambda kind: self.api.rows(f"/hr/config/{kind}?entity={e}")  # noqa: E731
        if not ref("jobs"):
            for code, name, isco in [
                ("SG", "Secrétaire général", "1112"),
                ("CHEF-SVC", "Chef de service", "1213"),
                ("COMPTA", "Comptable", "2411"),
                ("AGENT-ADM", "Agent administratif", "4110"),
                ("TECH", "Technicien", "3112"),
                ("CHAUF", "Chauffeur", "8322"),
            ]:
                self.api.post("/hr/config/jobs", {"entity_id": e, "code": code, "name": name, "isco_code": isco})
        jobs, etype, ctype = ref("jobs"), first(ref("employee-types")), first(ref("contract-types"))
        from omni.core.models import Unit

        units = list(Unit.objects.filter(entity=self.entity).values_list("id", flat=True))
        people = [
            ("MBARGA", "Paul", "1", "1985-03-12", 450000),
            ("NGO BAYIHA", "Esther", "2", "1990-07-25", 380000),
            ("TCHOUPO", "Alain", "1", "1978-11-02", 520000),
            ("ESSOMBA", "Brigitte", "2", "1994-01-18", 310000),
            ("FOUDA", "Jean-Marc", "1", "1988-09-30", 400000),
            ("ATANGANA", "Sylvie", "2", "1983-05-07", 610000),
        ]
        existing = {r.get("last_name"): r for r in self.api.rows(f"/hr/employees?entity={e}&state=all&limit=100")}
        id_doc = next((d for d in ref("document-types") if "identit" in d["name"].lower()), None)
        for i, (last, firsts, sex, born, salary) in enumerate(people):
            emp = existing.get(last) or self.api.post(
                "/hr/employees",
                {
                    "entity_id": e,
                    "employee_type_id": etype and etype["id"],
                    "last_name": last,
                    "first_names": firsts,
                    "sex": sex,
                    "birth_date": born,
                    "nationality": "CM",
                    "phone": f"+2376990000{i:02d}",
                    "confirm_not_duplicate": "on",
                },
            )
            if not emp or not ctype or not jobs or not units:
                continue
            if self.api.rows(f"/hr/contracts?employee={emp['id']}"):
                continue
            if id_doc:
                self.api.upload(
                    f"/hr/employees/{emp['id']}/documents",
                    {
                        "document_type_id": id_doc["id"],
                        "reference": f"CNI-{100245 + i}",
                        "issued_on": "2022-01-10",
                        "expires_on": "2032-01-09",
                    },
                )
            contract = self.api.post(
                f"/hr/employees/{emp['id']}/contracts",
                {
                    "contract_type_id": ctype["id"],
                    "job_id": jobs[i % len(jobs)]["id"],
                    "unit_id": units[i % len(units)],
                    "starts_on": self.day(-400 + i * 60),
                    "base_salary": str(salary),
                    "weekly_hours": "40",
                },
            )
            if contract and i < 5:  # the last one stays a draft, to show the signing step
                self.api.post(f"/hr/contracts/{contract['id']}/sign", {"date": self.day(-401 + i * 60)})

    def seed_helpdesk(self) -> None:
        e, B = self.e, "/helpdesk"
        if self.skip("helpdesk", f"{B}/tickets?entity={e}&status=new,assigned,in_progress,waiting,resolved"):
            return
        refs = self.api.get(f"{B}/references?entity={e}") or {}
        cats = {c["code"]: c for c in refs.get("categories", [])}
        cat = lambda code: (cats.get(code) or next(iter(cats.values()), {})).get("id")  # noqa: E731
        tickets = [
            ("Pas d'accès à Internet au bureau des mariages", "network", "high", "high", "start"),
            ("Imprimante du service état civil bloquée", "hardware", "medium", "high", "start"),
            ("Création d'un compte pour un nouvel agent", "access", "low", "medium", None),
            ("Logiciel de paie : message d'erreur à l'ouverture", "software", "medium", "medium", "resolve"),
            ("Écran du poste d'accueil qui scintille", "hardware", "low", "low", None),
        ]
        for title, code, impact, urgency, then in tickets:
            t = self.api.post(
                f"{B}/tickets",
                {
                    "entity_id": e,
                    "title": title,
                    "category_id": cat(code),
                    "impact": impact,
                    "urgency": urgency,
                    "description": "Signalé par le service concerné.",
                },
            )
            if t and then:
                self.api.post(f"{B}/tickets/{t['id']}/start")
                if then == "resolve":
                    self.api.post(f"{B}/tickets/{t['id']}/resolve", {"text": "Mise à jour installée, poste redémarré."})
        types = {c["code"]: c for c in refs.get("asset_types", [])}
        for name, code, serial in [
            ("Portable Dell Latitude 5440", "laptop", "DL5440-0012"),
            ("Portable HP ProBook 450", "laptop", "HP450-3381"),
            ("Imprimante Canon iR 2425", "printer", "CN2425-7719"),
        ]:
            tid = (types.get(code) or next(iter(types.values()), {})).get("id")
            self.api.post(f"{B}/assets", {"entity_id": e, "name": name, "type_id": tid, "serial_number": serial})

    def seed_maintenance(self) -> None:
        e, B = self.e, "/maintenance"
        if self.skip("maintenance", f"{B}/equipment?entity={e}"):
            return
        site = first(self.api.rows(f"{B}/sites?entity={e}")) or self.api.post(
            f"{B}/sites", {"entity_id": e, "code": "HDV", "name": "Hôtel de ville", "unit_id": self.unit("techn")}
        )
        refs = self.api.get(f"{B}/references?entity={e}") or {}
        types = {t["code"]: t for t in refs.get("equipment-types", [])}
        tid = lambda code: (types.get(code) or next(iter(types.values()), {})).get("id")  # noqa: E731
        made = []
        for name, code, serial in [
            ("Groupe électrogène 60 kVA", "machine", "GE60-2291"),
            ("Climatiseur salle du conseil", "machine", "CL-8812"),
            ("Pompe du château d'eau", "machine", "PMP-0457"),
            ("Ascenseur bâtiment administratif", "machine", "ASC-1120"),
        ]:
            eq = self.api.post(
                f"{B}/equipment",
                {
                    "entity_id": e,
                    "name": name,
                    "type_id": tid(code),
                    "site_id": site and site["id"],
                    "serial_number": serial,
                },
            )
            if eq:
                made.append(eq)
        tech = get_user_model().objects.filter(username="technique").first()
        for eq, text, accept in zip(
            made,
            ["Le groupe ne démarre plus", "Bruit anormal et fuite d'eau", "Débit faible au refoulement"],
            [True, True, False],
            strict=False,
        ):
            req = self.api.post(f"{B}/requests", {"entity_id": e, "description": text, "equipment_id": eq["id"]})
            if req and accept and tech:
                wo = self.api.post(
                    f"{B}/requests/{req['id']}/accept",
                    {"technician_id": tech.pk, "planned_start": f"{self.day(1)}T08:00:00Z"},
                )
                if wo and text.startswith("Bruit"):
                    self.api.post(f"{B}/work-orders/{wo['id']}/start")

    def seed_recruitment(self) -> None:
        e, B = self.e, "/recruitment"
        if self.skip("recruitment", f"{B}/openings?entity={e}"):
            return
        lists = self.api.get(f"{B}/lists?entity={e}") or {}
        pipeline = first(lists.get("pipelines") or [])
        if not pipeline:
            return
        jobs = (
            self.api.rows(f"/hr/config/jobs?entity={e}")
            if "omni_hr" in {a.label for a in apps.get_app_configs()}
            else []
        )
        openings = [
            ("Comptable principal", "COMPTA", "Douala 1er", 6),
            ("Technicien en informatique", "TECH", "Douala 1er", 4),
            ("Chauffeur de direction", "CHAUF", "Bonanjo", 0),
        ]
        candidates = [
            ("NKOULOU", "Hervé"),
            ("MANGA", "Christelle"),
            ("BELLO", "Ibrahim"),
            ("EKANI", "Danielle"),
            ("NJOYA", "Rachid"),
            ("EYENGA", "Pauline"),
        ]
        for n, (title, job_code, where, count) in enumerate(openings):
            job = next((j for j in jobs if j["code"] == job_code), None)
            reason = first(lists.get("reasons") or [])
            req = (
                job
                and reason
                and self.api.post(
                    f"{B}/requisitions",
                    {
                        "entity_id": e,
                        "job_id": job["id"],
                        "unit_id": self.unit(),
                        "reason_id": reason["id"],
                        "headcount": 1,
                        "contract_kind": "permanent",
                        "justification": "Poste vacant à pourvoir.",
                    },
                )
            )
            if not req:
                continue
            self.api.post(f"{B}/requisitions/{req['id']}/submit", {"entity_id": e})
            self.api.post(f"{B}/requisitions/{req['id']}/validate", {"entity_id": e})
            self.second.post(f"{B}/requisitions/{req['id']}/approve", {"entity_id": e})  # RG02: another approver
            o = self.api.post(
                f"{B}/openings",
                {
                    "entity_id": e,
                    "template_id": pipeline["id"],
                    "requisition_id": req["id"],
                    "title": title,
                    "deadline": self.day(30 + n * 10),
                    "location": where,
                },
            )
            if not o:
                continue
            self.api.post(f"{B}/openings/{o['id']}/publish", {"entity_id": e})
            for k in range(count):
                last, firsts = candidates[(k + n * 2) % len(candidates)]
                a = self.api.post(
                    f"{B}/openings/{o['id']}/applications",
                    {
                        "entity_id": e,
                        "last_name": last,
                        "first_names": firsts,
                        "city": "Douala",
                        "email": f"{firsts.lower()}.{last.lower()}{n}@exemple.cm",
                        "phone": f"+2376770{n}{k:04d}",
                        "confirm_not_duplicate": "on",
                    },
                )
                stages = (self.api.get(f"{B}/openings/{o['id']}?entity={e}") or {}).get("stages") or []
                if a and len(stages) > 1 and k % 3:
                    self.api.post(
                        f"{B}/applications/{a['id']}/move",
                        {"entity_id": e, "stage_id": stages[min(k % 3, len(stages) - 1)]["id"]},
                    )

    def member(self, username: str) -> int | None:
        user = get_user_model().objects.filter(username=username).first()
        return user.pk if user else None

    def refs(self, path: str) -> dict:
        return self.api.get(f"{path}?entity={self.e}") or {}

    def seed_field_service(self) -> None:
        e, B = self.e, "/field"
        if self.skip("field_service", f"{B}/interventions?entity={e}"):
            return
        types = self.refs(f"{B}/references").get("types") or []
        from django.apps import apps as registry

        contacts = (
            list(
                registry.get_model("omni_contacts", "Contact")
                .objects.filter(entity_id=e)
                .values_list("id", flat=True)[:4]
            )
            if "omni_contacts" in self.loaded
            else []
        )
        if not types or not contacts:
            return
        jobs = [
            ("Réparation de l'éclairage public", "Rue Joss", "high"),
            ("Entretien des climatiseurs de la mairie annexe", "Akwa", "normal"),
            ("Dépannage de la pompe du marché", "Marché central", "urgent"),
            ("Inspection du réseau d'eau du quartier", "Bonanjo", "low"),
        ]
        for n, (title, place, prio) in enumerate(jobs):
            self.api.post(
                f"{B}/interventions",
                {
                    "entity_id": e,
                    "customer_id": str(contacts[n % len(contacts)]),
                    "type_id": types[n % len(types)]["id"],
                    "title": title,
                    "description": "Demande reçue par le service technique.",
                    "priority": prio,
                    "wanted_by": self.day(3 + n),
                    "site": {"name": place, "city": "Douala", "address": place},
                },
            )

    def seed_legal(self) -> None:
        e, B = self.e, "/legal"
        if self.skip("legal", f"{B}/matters?entity={e}"):
            return
        types = self.refs(f"{B}/references").get("types") or []
        for n, (title, opponent) in enumerate(
            [
                ("Litige foncier : parcelle du marché Sandaga", "Société IMMO-LITTORAL"),
                ("Recouvrement de taxes communales impayées", "Établissements KAMDEM"),
                ("Contrat de concession de l'éclairage public", "ÉCLAIRE SARL"),
                ("Recours d'un agent contre une sanction", "M. DJOMO"),
            ]
        ):
            self.api.post(
                f"{B}/matters",
                {
                    "entity_id": e,
                    "type_id": types[n % len(types)]["id"] if types else None,
                    "title": title,
                    "opponent": opponent,
                    "owner_id": self.member("sg"),
                    "description": "Dossier ouvert à la demande du secrétariat général.",
                },
            )

    def seed_quality(self) -> None:
        e, B = self.e, "/quality"
        self.stdout.write("quality: seeding (missing parts only)")
        known = {r.get("title") for r in self.api.rows(f"{B}/nonconformities?entity={e}")}
        for title, source in [
            ("Retard de délivrance des actes de naissance", "customer"),
            ("Registre d'état civil incomplet", "audit"),
            ("Courrier enregistré sans date de réception", "internal"),
        ]:
            if title in known:
                continue
            nc = self.api.post(
                f"{B}/nonconformities",
                {
                    "entity_id": e,
                    "title": title,
                    "source": source,
                    "description": "Constat relevé lors du contrôle mensuel.",
                    **({"customer": "Association des usagers de Douala 1er"} if source == "customer" else {}),
                },
            )

        if not self.api.rows(f"{B}/actions?entity={e}"):
            for nc in self.api.rows(f"{B}/nonconformities?entity={e}")[:2]:
                self.api.post(
                    f"{B}/actions",
                    {
                        "entity_id": e,
                        "nonconformity_id": nc["id"],
                        "kind": "corrective",
                        "owner_id": self.member("sg"),
                        "due_on": self.day(30),
                        "title": f"Action corrective : {nc['title'][:150]}",
                    },
                )

    def seed_fleet(self) -> None:
        e, B = self.e, "/fleet"
        if self.skip("fleet", f"{B}/vehicles?entity={e}"):
            return
        types = {t["code"]: t for t in self.refs(f"{B}/references").get("vehicle_types") or []}
        for plate, code, make, model in [
            ("LT 482 AB", "car", "Toyota", "Corolla"),
            ("LT 117 CD", "van", "Renault", "Master"),
            ("LT 905 EF", "truck", "Isuzu", "NPR"),
            ("LT 330 GH", "motorbike", "Yamaha", "AG 200"),
        ]:
            self.api.post(
                f"{B}/vehicles",
                {
                    "entity_id": e,
                    "plate": plate,
                    "type_id": types.get(code, {}).get("id"),
                    "make": make,
                    "model": model,
                    "fuel": "diesel",
                    "year": 2021,
                },
            )
        tech = get_user_model().objects.filter(username="technique").first()
        if tech:
            self.api.post(
                f"{B}/drivers",
                {
                    "entity_id": e,
                    "user_id": tech.pk,
                    "licence_number": "CM-DLA-2019-44871",
                    "licence_categories": "B, C",
                    "licence_expires_on": self.day(900),
                },
            )

    def seed_internal_audit(self) -> None:
        e, B = self.e, "/internal-audit"
        if self.skip("internal_audit", f"{B}/audits?entity={e}"):
            return
        types = self.refs(f"{B}/references").get("types") or []
        if not self.refs(f"{B}/references").get("plans"):
            self.api.post(
                f"{B}/plans",
                {"entity_id": e, "year": self.today.year + 1, "title": f"Plan d'audit {self.today.year + 1}"},
            )
        for n, title in enumerate(
            ["Audit de la régie des recettes", "Audit du processus d'état civil", "Audit des marchés publics"]
        ):
            self.api.post(
                f"{B}/audits",
                {
                    "entity_id": e,
                    "type_id": types[n % len(types)]["id"] if types else None,
                    "title": title,
                    "lead_id": self.member("sg"),
                    "objective": "Vérifier la conformité et l'efficacité des contrôles.",
                    "planned_start": self.day(10 + 20 * n),
                    "planned_end": self.day(25 + 20 * n),
                },
            )

    def seed_privacy(self) -> None:
        e, B = self.e, "/privacy"
        if self.skip("privacy", f"{B}/processings?entity={e}"):
            return
        cats = [c["id"] for c in self.refs(f"{B}/references").get("categories") or []][:3]
        for name, basis, purpose in [
            ("Gestion de l'état civil", "legal_obligation", "Tenue des registres d'état civil"),
            ("Gestion du personnel", "contract", "Administration des agents communaux"),
            ("Vidéosurveillance de l'hôtel de ville", "legitimate_interest", "Sécurité des biens et des personnes"),
        ]:
            self.api.post(
                f"{B}/processings",
                {
                    "entity_id": e,
                    "name": name,
                    "legal_basis": basis,
                    "purpose": purpose,
                    "category_ids": cats,
                    "retention": "10 ans",
                },
            )
        self.api.post(
            f"{B}/requests",
            {
                "entity_id": e,
                "kind": "access",
                "requester_name": "Mme NDOUMBE Carine",
                "requester_email": "c.ndoumbe@exemple.cm",
                "details": "Copie de mes données.",
            },
        )
        self.api.post(
            f"{B}/breaches",
            {
                "entity_id": e,
                "title": "Perte d'une clé USB du service du personnel",
                "description": "Clé non chiffrée contenant une liste d'agents.",
                "occurred_at": f"{self.day(-3)}T10:00:00Z",
            },
        )

    def seed_payroll(self) -> None:
        e, B = self.e, "/payroll"
        periods = self.api.get(f"{B}/periods?entity={e}") or []
        if periods:
            self.stdout.write("payroll: data already present, skipped")
            return
        self.stdout.write("payroll: seeding")
        last = self.today.replace(day=1) - dt.timedelta(days=1)
        # Left open: calculating needs a closed attendance period first (RG07), done by the user.
        self.api.post(f"{B}/periods", {"entity_id": e, "year": last.year, "month": last.month})

    def seed_analytic(self) -> None:
        e, B = self.e, "/analytic"
        if self.api.rows(f"{B}/sections?entity={e}"):
            self.stdout.write("analytic: data already present, skipped")
            return
        self.stdout.write("analytic: seeding")
        made = {}
        for code, name, parent in [("sg", "Secrétariat général", None), ("etat-civil", "État civil", None),
                                   ("tech", "Services techniques", None), ("voirie", "Voirie", "tech"),
                                   ("eclairage", "Éclairage public", "tech"), ("finances", "Finances", None)]:
            sec = self.api.post(f"{B}/sections", {"entity_id": e, "axis": "cost_centers", "code": code, "name": name,
                                                  "parent_id": made.get(parent)})
            if sec:
                made[code] = sec["id"]
        for name, prefix, split in [
            ("Achats et charges externes", "6", {"sg": 40, "etat-civil": 20, "voirie": 25, "finances": 15}),
            ("Locations", "622", {"sg": 50, "etat-civil": 50}),
            ("Personnel", "66", {"sg": 30, "etat-civil": 30, "voirie": 20, "eclairage": 10, "finances": 10}),
            ("Recettes", "7", {"etat-civil": 60, "voirie": 40}),
        ]:
            shares = [{"section_id": made[k], "percent": v} for k, v in split.items() if k in made]
            self.api.post(f"{B}/rules", {"entity_id": e, "axis": "cost_centers", "name": name,
                                         "account_prefix": prefix, "shares": shares})
        self.api.post(f"{B}/rebuild", {"entity_id": e, "start": f"{self.today.year}-01-01",
                                       "end": f"{self.today.year}-12-31"})

    def seed_budgets(self) -> None:
        """Module 29: budget of the current year voted by the mayor (SoD1), with commitments and a transfer."""
        e, B, year = self.e, "/budgets", self.today.year
        if self.api.rows(f"{B}?entity={e}"):
            self.stdout.write("budgets: data already present, skipped")
            return
        self.stdout.write("budgets: seeding")
        b = self.api.post(B, {"entity_id": e, "name": f"Budget primitif {year}", "year": year})
        if not b:
            return
        lines = {}
        for code, label, kind, prefix, amount in [
            ("FOU", "Fournitures et petit équipement", "expense", "60", "6000000"),
            ("LOY", "Locations et charges locatives", "expense", "622", "4800000"),
            ("PER", "Charges de personnel", "expense", "66", "48000000"),
            ("ENT", "Entretien de la voirie", "expense", "605", "9000000"),
            ("REC", "Droits, taxes et services rendus", "income", "70", "75000000"),
        ]:
            ln = self.api.post(f"{B}/lines", {"budget_id": b["id"], "code": code, "label": label, "kind": kind,
                                              "account_prefix": prefix, "amount": amount})
            if ln:
                lines[code] = ln["id"]
        self.api.post(f"{B}/{b['id']}/submit", {})
        self.second.post(f"{B}/{b['id']}/vote", {"reference": f"DEL-{year}-004", "voted_on": f"{year}-01-15"})
        for code, label, supplier, amount in [
            ("FOU", "Ramettes et consommables du trimestre", "Papeterie du Littoral", "1250000"),
            ("ENT", "Rebouchage des nids-de-poule, rue Joss", "BTP Wouri", "5400000"),
            ("LOY", "Loyer de l'annexe d'état civil", "SCI Akwa", "3900000"),
        ]:
            if code in lines:
                self.api.post(f"{B}/commitments", {"entity_id": e, "line_id": lines[code], "label": label,
                                                   "supplier": supplier, "amount": amount})
        if "FOU" in lines and "ENT" in lines:
            self.api.post(f"{B}/transfers", {"source_id": lines["FOU"], "target_id": lines["ENT"],
                                             "amount": "1000000", "reason": "Saison des pluies : travaux urgents"})

    def seed_fixed_assets(self) -> None:
        """Module 30: assets put in service this year, depreciation posted, one sale and an inventory in progress."""
        e, B, year = self.e, "/fixed-assets", self.today.year
        if self.api.rows(f"{B}/assets?entity={e}&state=all"):
            self.stdout.write("fixed_assets: data already present, skipped")
            return
        self.stdout.write("fixed_assets: seeding")
        cats = {c["code"]: c["id"] for c in self.api.rows(f"{B}/categories?entity={e}")}
        made = {}
        for key, name, cat, month, cost, years, place, holder in [
            ("copier", "Photocopieur multifonction Canon", "office", 1, "4200000", 5, "Secrétariat général",
             "M. Ekane"),
            ("desks", "Mobilier du bureau d'état civil", "office", 2, "2750000", 10, "État civil", "Mme Ngo Bayiha"),
            ("pickup", "Pick-up Toyota Hilux", "vehicles", 3, "18500000", 4, "Garage municipal", "Service technique"),
            ("moto", "Moto Yamaha 125 (agents de relance)", "vehicles", 2, "1450000", 4, "Garage municipal",
             "Régie des recettes"),
            ("software", "Logiciel de gestion de l'état civil", "software", 4, "6000000", 3, "Serveur mairie",
             "DSI"),
            ("genset", "Groupe électrogène 60 kVA", "buildings", 5, "9800000", 10, "Hôtel de ville",
             "Service technique"),
        ]:
            if cat not in cats:
                continue
            a = self.api.post(f"{B}/assets", {"entity_id": e, "name": name, "category_id": cats[cat],
                                              "acquisition_date": f"{year}-{month:02d}-10", "cost": cost,
                                              "years": years, "location": place, "holder": holder})
            if a:
                self.api.post(f"{B}/assets/{a['id']}/in-service", {"date": f"{year}-{month:02d}-15"})
                made[key] = a["id"]
        if "genset" in made and "office" in cats:
            self.api.post(f"{B}/assets", {"entity_id": e, "name": "Alternateur de rechange",
                                          "category_id": cats["office"],
                                          "acquisition_date": f"{year}-06-01", "cost": "1200000", "years": 5,
                                          "parent_id": made["genset"], "location": "Hôtel de ville"})
        self.api.post(f"{B}/depreciation", {"entity_id": e, "until": self.day(0)})
        if "moto" in made:
            self.api.post(f"{B}/assets/{made['moto']}/dispose", {"date": self.day(-20), "price": "1100000",
                                                                 "counterpart_account": "521",
                                                                 "reason": "Vendue aux enchères municipales"})
        self.api.post(f"{B}/inventories", {"entity_id": e, "name": f"Inventaire physique {year}",
                                           "date": self.day(0)})

    def seed_payments(self) -> None:
        """Module 28: treasury accounts linked to the methods, receipts with documents, a refund, a void, a batch."""
        from django.core.management import call_command

        e, B, T = self.e, "/payments", "/treasury"
        if self.api.rows(f"{B}/payments?entity_id={e}"):
            self.stdout.write("payments: data already present, skipped")
            return
        self.stdout.write("payments: seeding")
        call_command("omni_defaults", module="payments", entity=e, stdout=self.stdout)
        accounts = {a["code"]: a["id"] for a in self.api.rows(f"{T}/accounts?entity={e}")}
        for code, name, kind, institution, opening in [
            ("caisse-regie", "Caisse de la régie des recettes", "cash", "", "150000"),
            ("banque-afb", "Compte courant Afriland First Bank", "bank", "Afriland First Bank", "25000000"),
            ("momo", "Compte marchand Mobile Money", "mobile_money", "MTN MoMo", "0"),
        ]:
            if code not in accounts:
                a = self.api.post(f"{T}/accounts", {"entity_id": e, "code": code, "name": name, "kind": kind,
                                                    "currency": "XAF", "institution": institution,
                                                    "opening_balance": opening,
                                                    "opening_date": f"{self.today.year}-01-01"})
                if a:
                    accounts[code] = a["id"]
        target = {"cash": "caisse-regie", "mobile_money": "momo", "card": "banque-afb",
                  "bank_transfer": "banque-afb", "cheque": "banque-afb"}
        methods = {}
        for m in self.api.rows(f"{B}/methods?entity_id={e}"):
            methods[m["code"]] = m["id"]
            if not m["account_id"] and target.get(m["code"]) in accounts:
                fee = "1" if m["code"] == "mobile_money" else "0"
                self.api.call("PATCH", f"{B}/methods/{m['id']}", {"account_id": accounts[target[m["code"]]],
                                                                    "fee_rate": fee})
        people = [c["id"] for c in self.api.rows(f"/contacts?entity={e}&limit=20")]

        def pay(amount, method, label, direction="in", ref="", confirm=True, docs=(), party=0):
            p = self.api.post(f"{B}/payments", {"entity_id": e, "direction": direction, "amount": amount,
                                                "method_id": methods[method], "label": label, "currency": "XAF",
                                                "date": self.day(-party % 9), "reference": ref,
                                                **({"party_id": people[party % len(people)]} if people else {})})
            if not p:
                return None
            for src, ref_doc, doc_label, part in docs:
                self.api.post(f"{B}/payments/{p['id']}/allocate", {"source": src, "source_ref": ref_doc,
                                                                    "label": doc_label, "amount": part})
            if confirm:
                self.api.post(f"{B}/payments/{p['id']}/confirm", {})
            return p

        if not methods:
            return
        pay("25000", "cash", "Droit de place, marché central", party=0)
        pay("12000", "cash", "Copie intégrale d'acte de naissance (x4)", party=1)
        pay("180000", "mobile_money", "Taxe de stationnement, trimestre", ref="MP261220.1432.A81", party=2,
            docs=[("sales", "FAC-2026-0141", "Avis FAC-2026-0141", "120000"),
                  ("sales", "FAC-2026-0152", "Avis FAC-2026-0152", "60000")])
        p = pay("450000", "bank_transfer", "Loyer boutique communale, décembre", ref="VIR-88213", party=3,
                docs=[("rent", "BAIL-017", "Bail boutique n° 17", "450000")])
        if p:
            self.api.post(f"{B}/payments/{p['id']}/refund", {"amount": "50000",
                                                             "reason": "Trop-perçu sur charges"})
        v = pay("75000", "cheque", "Permis de bâtir, frais d'instruction", ref="CHQ-0045123", party=4)
        if v:
            self.api.post(f"{B}/payments/{v['id']}/void", {"reason": "Chèque rejeté : provision insuffisante"})
        pay("30000", "mobile_money", "Célébration de mariage", party=5, confirm=False)
        batch = self.api.post(f"{B}/batches", {"entity_id": e, "label": "Fournisseurs — fin décembre",
                                               "date": self.day(0)})
        outs = [pay(amount, "bank_transfer", label, direction="out", ref=ref, confirm=False, party=i + 6)
                for i, (amount, label, ref) in enumerate([
                    ("1250000", "Papeterie du Littoral — FA 2026-318", "VIR-OUT-0912"),
                    ("3900000", "SCI Akwa — loyer annexe état civil", "VIR-OUT-0913"),
                    ("640000", "Eneo — électricité hôtel de ville", "VIR-OUT-0914")])]
        if batch:
            self.api.post(f"{B}/batches/{batch['id']}/add", {"payment_ids": [o["id"] for o in outs if o]})

    def seed_collections(self) -> None:
        """Module 126: customer invoices of various ages in accounting, a run, then a promise, a dispute and a
        hand-over to litigation."""
        e, B, year = self.e, "/collections", self.today.year
        if self.api.rows(f"{B}/cases?entity={e}&status=all"):
            self.stdout.write("collections: data already present, skipped")
            return
        self.stdout.write("collections: seeding")
        customers = [
            ("CLI-0007", "Boulangerie La Joie d'Akwa", [(-150, "420000"), (-75, "260000"), (-10, "90000")]),
            ("CLI-0012", "Pharmacie du Port", [(-95, "1350000"), (-40, "300000")]),
            ("CLI-0019", "Hôtel Beau Rivage", [(-62, "2750000"), (-20, "1100000")]),
            ("CLI-0023", "Garage Ets. Mbappé & Fils", [(-38, "185000"), (12, "185000")]),
            ("CLI-0031", "SCI Bonapriso Immobilier", [(-200, "4800000")]),
            ("CLI-0044", "Supermarché Mahima Bali", [(-25, "640000"), (5, "640000")]),
        ]
        for ref, name, invoices in customers:
            for n, (due_in, amount) in enumerate(invoices, 1):
                due = self.today + dt.timedelta(days=due_in)
                date = max(due - dt.timedelta(days=30), dt.date(year, 1, 2))
                self.api.post("/accounting/entries", {
                    "entity_id": e, "journal": "VT", "date": date.isoformat(), "post": True,
                    "label": f"Redevance d'occupation {ref}-{n}", "reference": f"{ref}-{n}",
                    "lines": [{"account": "411", "debit": amount, "partner_ref": ref, "partner_name": name,
                               "due_date": due.isoformat(), "label": f"Avis {ref}-{n}"},
                              {"account": "701", "credit": amount, "label": f"Avis {ref}-{n}"}]})
        self.api.post("/accounting/entries", {
            "entity_id": e, "journal": "BQ", "date": self.day(-30), "post": True, "label": "Acompte Pharmacie du Port",
            "lines": [{"account": "521", "debit": "500000"},
                      {"account": "411", "credit": "500000", "partner_ref": "CLI-0012",
                       "partner_name": "Pharmacie du Port"}]})
        self.api.post(f"{B}/run", {"entity_id": e})
        cases = {c["partner_ref"]: c["id"] for c in self.api.rows(f"{B}/cases?entity={e}")}
        emails = {"CLI-0007": "compta@lajoie-akwa.cm", "CLI-0023": "gestion@mbappe-fils.cm",
                  "CLI-0044": "fournisseurs@mahima-bali.cm"}
        for ref, email in emails.items():
            if ref in cases:
                self.api.post(f"{B}/cases/{cases[ref]}/email", {"email": email})
        if "CLI-0019" in cases:
            self.api.post(f"{B}/cases/{cases['CLI-0019']}/plan", {"installments": 3, "first_due": self.day(15),
                                                                  "note": "Accord du directeur financier"})
        if "CLI-0012" in cases:
            self.api.post(f"{B}/cases/{cases['CLI-0012']}/dispute", {
                "amount": "300000", "reason": "Le client conteste la surface facturée (12 m² au lieu de 18 m²)"})
        if "CLI-0031" in cases:
            self.api.post(f"{B}/cases/{cases['CLI-0031']}/legal", {
                "reason": "Quatre relances et mise en demeure restées sans réponse"})
        reminders = self.api.rows(f"{B}/reminders?entity={e}&state=to_send")
        for r in reminders[:2]:
            self.api.post(f"{B}/reminders/{r['id']}/send", {})

    def seed_education(self) -> None:
        """Modules 42, 43, 105, 106 — through their services (see seed_education_demo)."""
        from django.core.management import call_command
        call_command("seed_education_demo", entity=self.e, stdout=self.stdout)

    def seed_culture_agri(self) -> None:
        """Modules 71, 72, 82, 83, 84, 85 (see seed_culture_agri_demo)."""
        from django.core.management import call_command
        call_command("seed_culture_agri_demo", entity=self.e, stdout=self.stdout)

    def seed_transport(self) -> None:
        """Modules 49, 63, 64, 65, 92, 93 (see seed_transport_demo)."""
        from django.core.management import call_command
        call_command("seed_transport_demo", entity=self.e, stdout=self.stdout)

    def seed_sector(self) -> None:
        """The 27 sector modules on omni/sector.py: shop, restaurant, hotel, real estate… (see seed_sector_demo)."""
        from django.core.management import call_command
        call_command("seed_sector_demo", entity=self.e, stdout=self.stdout)

    def seed_realestate(self) -> None:
        """Real estate v0.2 (48; see seed_realestate_demo), on top of the sector demo."""
        from django.core.management import call_command
        call_command("seed_realestate_demo", entity=self.e, stdout=self.stdout)

    def seed_commercial(self) -> None:
        """Modules 142 CRM, 24 Marketing, 73 Communication (see seed_commercial_demo)."""
        from django.core.management import call_command
        call_command("seed_commercial_demo", entity=self.e, stdout=self.stdout)

    def seed_ohs(self) -> None:
        """Module 128 SST (see ohs_demo)."""
        from django.core.management import call_command
        call_command("ohs_demo", entity=self.e, stdout=self.stdout)


SEEDERS = [
    "analytic",
    "budgets",
    "fixed_assets",
    "payments",
    "collections",
    "education",
    "culture_agri",
    "transport",
    "sector",
    "realestate",
    "commercial",
    "hr",
    "payroll",
    "recruitment",
    "ohs",
    "helpdesk",
    "maintenance",
    "field_service",
    "legal",
    "quality",
    "fleet",
    "internal_audit",
    "privacy",
]

# Seeders that cover several modules (each checks which of its modules are enabled)
GROUPS = {"education", "culture_agri", "transport", "sector", "realestate", "commercial"}
