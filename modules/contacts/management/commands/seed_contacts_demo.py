"""Demo data for module 9: contact rights for the demo postes and a realistic address book.

    python manage.py seed_contacts_demo [--entity NAME]

Needs the entity and its postes (created by seed_correspondence_demo, which calls this command).
Contacts are created through the services (duplicate check, journal, events). A deliberate
near-duplicate ("Préfecture du Wouri" / "PREFECTURE DU WOURI") lets you try the merge.
Idempotent: existing contacts (same name) are kept.
"""
from __future__ import annotations

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from omni.core.models import Entity, Grant, Position

from ... import permissions as P
from ...models import Contact
from ...services import contact as svc

# poste title → contact rights (docs/01-cadrage.md, decision 3)
RIGHTS = {
    "Agent du courrier": [P.VIEW, P.ADD, P.CHANGE, P.VIEW_PERSONAL],
    "Secrétaire général": [P.VIEW, P.ADD, P.CHANGE, P.ARCHIVE, P.MERGE, P.VIEW_PERSONAL],
    "Chef du service technique": [P.VIEW],
    "Chef de l'état civil": [P.VIEW],
    "Maire": [P.VIEW],
}

COMPANIES = [
    ("Ministère de la Décentralisation", "contact@minddevel.example.cm", "+237 222 23 00 00", "Yaoundé", ["État"]),
    ("Préfecture du Wouri", "prefecture.wouri@example.cm", "+237 233 42 10 10", "Douala", ["État"]),
    ("ENEO Cameroun", "service.client@eneo.example.cm", "8010", "Douala", ["Fournisseur"]),
    ("Cabinet Fotso & Associés", "accueil@fotso.example.cm", "+237 699 11 22 33", "Douala", ["Avocat"]),
]
PEOPLE = [
    ("Marie Ngo Bassa", None, "", "marie.ngo@example.cm", "+237 677 45 12 90", "Akwa, Douala", ["Citoyen"]),
    ("Paul Etoundi", None, "", "p.etoundi@example.cm", "+237 690 00 11 22", "Bonapriso, Douala", ["Citoyen"]),
    ("Me Henri Fotso", "Cabinet Fotso & Associés", "Avocat associé", "h.fotso@fotso.example.cm",
     "+237 699 11 22 34", "", ["Avocat"]),
    ("Clarisse Mbia", "Préfecture du Wouri", "Secrétaire particulière", "c.mbia@example.cm",
     "+237 655 20 30 40", "", []),
]


class Command(BaseCommand):
    help = "Create contact rights for the demo postes and a demo address book."

    def add_arguments(self, parser):
        parser.add_argument("--entity", default="Mairie de Douala 1er")

    @transaction.atomic
    def handle(self, *args, entity: str, **options):
        hall = Entity.objects.filter(name=entity).first()
        if hall is None:
            raise CommandError(f"Entity “{entity}” not found. Run seed_correspondence_demo first.")
        for title, perms in RIGHTS.items():
            for position in Position.objects.filter(unit__entity=hall, title=title):
                for p in perms:
                    Grant.objects.get_or_create(position=position, permission=p, scope="entity", deny=False)

        actor = get_user_model().objects.filter(is_superuser=True).first()
        created = 0

        def ensure(name: str, kind: str, allow_duplicate: bool = False, **fields) -> Contact:
            nonlocal created
            existing = Contact.objects.filter(entity=hall, name=name).first()
            if existing:
                return existing
            created += 1
            return svc.create_contact(actor=actor, entity_id=hall.id, kind=kind, name=name,
                                      allow_duplicate=allow_duplicate, **fields)

        orgs = {}
        for name, email, phone, city, tags in COMPANIES:
            orgs[name] = ensure(name, "company", email=email, phone=phone, city=city, country="CM", tags=tags)
        for name, org, job, email, phone, address, tags in PEOPLE:
            ensure(name, "person", company_id=orgs[org].id if org else None, job_title=job, email=email,
                   phone=phone, address=address, city="Douala", country="CM", tags=tags)
        # Deliberate duplicate typed differently: try “Fusionner” on the first one.
        ensure("PREFECTURE DU WOURI", "company", allow_duplicate=True, phone="+237 233-42-10-10",
               notes="Saisie en doublon lors de la réception d'un courrier.")

        self.stdout.write(self.style.SUCCESS(
            f"{hall.name}: {Contact.objects.filter(entity=hall).count()} contacts ({created} created)."))
