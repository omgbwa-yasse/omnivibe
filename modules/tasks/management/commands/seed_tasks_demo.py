"""Demo data for module 12: task rights for the demo postes and a few tasks.

    python manage.py seed_tasks_demo [--entity NAME]

Run after seed_correspondence_demo (entity, postes and users). Mail tasks are created by the
add-on correspondence_tasks when mail is assigned; this command adds rights and manual tasks.
Idempotent: manual tasks are only created when the entity has none.
"""
from __future__ import annotations

import datetime as dt

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from omni.core.models import Entity, Grant, Position, Unit

from ... import permissions as P
from ...models import Task
from ...services import task as svc

# poste title → (rights, scope of view/assign/change)
RIGHTS = {
    "Secrétaire général": (P.ALL, "entity"),
    "Chef du service technique": ([P.VIEW, P.ASSIGN, P.CHANGE], "unit"),
    "Chef de l'état civil": ([P.VIEW, P.ASSIGN, P.CHANGE], "unit"),
    "Agent du courrier": ([], "entity"),
    "Maire": ([P.VIEW], "entity"),
}


class Command(BaseCommand):
    help = "Create task rights for the demo postes and a few demo tasks."

    def add_arguments(self, parser):
        parser.add_argument("--entity", default="Mairie de Douala 1er")

    @transaction.atomic
    def handle(self, *args, entity: str, **options):
        hall = Entity.objects.filter(name=entity).first()
        if hall is None:
            raise CommandError(f"Entity “{entity}” not found. Run seed_correspondence_demo first.")
        for title, (perms, scope) in RIGHTS.items():
            for position in Position.objects.filter(unit__entity=hall, title=title):
                for p in perms:
                    Grant.objects.get_or_create(position=position, permission=p, scope=scope, deny=False)
                Grant.objects.get_or_create(position=position, permission=P.ADD, scope="entity", deny=False)

        if Task.objects.filter(entity=hall, source_type="").exists():
            self.stdout.write("Manual tasks already exist: skipped.")
        else:
            users = {u.username: u for u in get_user_model().objects.filter(
                username__in=["sg", "technique", "etatcivil", "agent"])}
            unit = {u.name: u for u in Unit.objects.filter(entity=hall)}
            today = timezone.localdate()
            sg = users["sg"]
            session = svc.create_task(actor=sg, entity_id=hall.id, title="Préparer la session du conseil municipal",
                                      priority="high", due_on=today + dt.timedelta(days=12), assignee_id=sg.pk,
                                      unit_id=unit["Secrétariat général"].id,
                                      description="Ordre du jour, convocations, salle.")
            svc.create_task(actor=sg, entity_id=hall.id, title="Envoyer les convocations", parent=session,
                            assignee_id=users["agent"].pk, due_on=today + dt.timedelta(days=5))
            svc.create_task(actor=sg, entity_id=hall.id, title="Réserver la salle des fêtes", parent=session,
                            assignee_id=users["agent"].pk, due_on=today - dt.timedelta(days=1))
            lights = svc.create_task(actor=sg, entity_id=hall.id,
                                     title="Inventaire de l'éclairage public, quartier Akwa",
                                     unit_id=unit["Service technique"].id, due_on=today + dt.timedelta(days=20))
            svc.start_task(task=lights, actor=users["technique"])
            svc.create_task(actor=sg, entity_id=hall.id, title="Mettre à jour le registre des naissances",
                            unit_id=unit["État civil"].id, priority="low")
        self.stdout.write(self.style.SUCCESS(f"{hall.name}: {Task.objects.filter(entity=hall).count()} tasks."))
