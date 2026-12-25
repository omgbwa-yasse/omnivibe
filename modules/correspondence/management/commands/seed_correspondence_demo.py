"""Demo data for module 116: a town hall, its postes, rights, users and a realistic register.

    python manage.py seed_correspondence_demo [--password PASSWORD]

Idempotent for the structure (entity, units, postes, grants, users); mails are only created
when the entity has none. Mails go through the services: numbering, journal and events apply.
"""
from __future__ import annotations

import datetime as dt

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from modules.contacts.models import Contact
from omni.core.models import Assignment, Entity, Grant, Organisation, Position, Unit

from ... import permissions as P
from ...models import Mail
from ...services import mail as svc

POSTES = [
    # username, full name, unit, poste, permissions, scope
    ("agent", "Awa Nkolo", "Secrétariat général", "Agent du courrier", [P.VIEW, P.ADD, P.CHANGE], "entity"),
    ("sg", "Jean-Paul Mbarga", "Secrétariat général", "Secrétaire général",
     [P.VIEW, P.ADD, P.CHANGE, P.ASSIGN, P.CLOSE, P.DISMISS, P.VIEW_CONFIDENTIAL, P.ADMIN], "entity"),
    ("technique", "Samuel Ekwalla", "Service technique", "Chef du service technique",
     [P.VIEW, P.PROCESS, P.CLOSE], "unit"),
    ("etatcivil", "Brigitte Ngono", "État civil", "Chef de l'état civil", [P.VIEW, P.PROCESS, P.CLOSE], "unit"),
    ("maire", "Rose Ekambi", "Secrétariat général", "Maire", [P.VIEW, P.VIEW_CONFIDENTIAL], "entity"),
]
# Address book comes from module 9's own demo command (seed_contacts_demo).
CONTACTS = ["Ministère de la Décentralisation", "Préfecture du Wouri", "ENEO Cameroun", "Marie Ngo Bassa",
            "Paul Etoundi", "Cabinet Fotso & Associés"]


class Command(BaseCommand):
    help = "Create a demo town hall for the Correspondence module (users, rights, mail register)."

    def add_arguments(self, parser):
        parser.add_argument("--password", default="omni-demo", help="Password of every demo user")
        parser.add_argument("--entity", default="Mairie de Douala 1er")

    @transaction.atomic
    def handle(self, *args, password: str, entity: str, **options):
        User = get_user_model()
        org, _ = Organisation.objects.get_or_create(name="Communauté urbaine de Douala")
        hall, _ = Entity.objects.get_or_create(name=entity, defaults={"organisation": org, "country": "CM",
                                                                      "currency": "XAF", "country_pack": "pack_cm"})
        units = {n: Unit.objects.get_or_create(entity=hall, name=n)[0]
                 for n in ["Secrétariat général", "Service technique", "Service financier", "État civil"]}

        users = {}
        for username, full_name, unit, title, perms, scope in POSTES:
            position, _ = Position.objects.get_or_create(unit=units[unit], title=title)
            for p in perms:
                Grant.objects.get_or_create(position=position, permission=p, scope=scope, deny=False)
            if title == "Secrétaire général":  # also administers the core modules 5 and 121
                for core_perm in ("notifications.admin", "documents.admin", "api.manage_webhooks", "ai_assistant.admin",
                                  "ai_assistant.view_usage", "studio.design", "studio.publish", "studio.install",
                                  "cloud_billing.manage"):
                    Grant.objects.get_or_create(position=position, permission=core_perm, scope="entity", deny=False)
            Grant.objects.get_or_create(position=position, permission="ai_assistant.use", scope="entity", deny=False)
            if scope == "unit":  # answers are registered entity-wide (docs/05-etats.md, A07)
                Grant.objects.get_or_create(position=position, permission=P.ADD, scope="entity", deny=False)
            first, last = full_name.split(" ", 1)
            user, created = User.objects.get_or_create(username=username,
                                                       defaults={"first_name": first, "last_name": last})
            if created:
                user.set_password(password)
                user.save()
            Assignment.objects.get_or_create(user=user, position=position)
            users[username] = user
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "", password)

        call_command("seed_contacts_demo", entity=hall.name, stdout=self.stdout)
        contacts = [Contact.objects.get(entity=hall, name=name) for name in CONTACTS]

        if Mail.objects.filter(entity=hall).exists():
            self.stdout.write("Register already has mail: skipped.")
        else:
            self._register(hall, users, units, contacts)

        self.stdout.write(self.style.SUCCESS(
            f"{hall.name}: {Mail.objects.filter(entity=hall).count()} mails. "
            f"Users (password “{password}”): {', '.join(u for u, *_ in POSTES)}, admin."))

    def _register(self, hall, users, units, c):
        today = timezone.localdate()
        day = lambda n: today - dt.timedelta(days=n)  # noqa: E731
        agent, sg, tech, ec = users["agent"], users["sg"], users["technique"], users["etatcivil"]

        def reg(ago, contact, subject, **kw):
            return svc.register_mail(actor=agent, entity_id=hall.id, direction=kw.pop("direction", "in"),
                                     correspondent_id=contact.id, subject=subject, date=day(ago), **kw)

        m1 = reg(20, c[0], "Circulaire sur le budget communal 2027", priority="urgent")
        svc.assign_mail(mail=m1, unit_id=units["Service financier"].id, actor=sg, due_on=today + dt.timedelta(days=8))
        m2 = reg(18, c[1], "Convocation à la réunion de coordination")
        svc.assign_mail(mail=m2, unit_id=units["Service technique"].id, actor=sg)
        svc.answer_mail(mail=m2, actor=tech, subject="Confirmation de présence", date=day(16))
        svc.close_mail(mail=m2, actor=tech)
        m3 = reg(15, c[2], "Facture de consommation de l'éclairage public")
        svc.assign_mail(mail=m3, unit_id=units["Service technique"].id, actor=sg, due_on=day(5))
        m4 = reg(12, c[3], "Demande d'acte de naissance")
        svc.assign_mail(mail=m4, unit_id=units["État civil"].id, actor=sg, due_on=day(1))
        svc.start_mail(mail=m4, actor=ec)
        reg(2, c[4], "Réclamation sur la voirie du quartier Akwa", priority="urgent")
        reg(1, c[5], "Mise en demeure : contrat de nettoyage", priority="urgent", confidential=True,
            summary="Le prestataire réclame le paiement de trois mois d'arriérés.")
        m7 = reg(9, c[4], "Prospectus publicitaire")
        svc.dismiss_mail(mail=m7, reason="Publicité sans objet administratif", actor=sg)
        out = reg(10, c[0], "Transmission du compte administratif 2025", direction="out")
        svc.close_mail(mail=out, actor=sg)
