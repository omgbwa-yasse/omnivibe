"""Demo data for module 10 (03-configuration § 3.5): rights, calendars and three weeks of events.

    python manage.py seed_calendar_demo [--entity NAME]

Run after seed_correspondence_demo (entity, postes and users). Idempotent: events are only
created when the entity has none.
"""
from __future__ import annotations

import datetime as dt

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from omni.core.models import Entity, Grant, Position, Unit

from ... import permissions as P
from ...models import Calendar, Event, EventCategory
from ...services import calendar as svc
from ...settings import tz

# poste title → [(right, scope)] (matrice 2.7)
RIGHTS = {
    "Secrétaire général": [(p, "entity") for p in P.ALL if p != P.VIEW_PRIVATE],
    "Chef du service technique": [(P.VIEW, "entity"), (P.ADD, "entity"), (P.CHANGE, "unit"), (P.CANCEL, "unit"),
                                  (P.MANAGE, "unit"), (P.REPORT, "unit")],
    "Chef de l'état civil": [(P.VIEW, "entity"), (P.ADD, "entity"), (P.CHANGE, "unit"), (P.CANCEL, "unit"),
                             (P.MANAGE, "unit"), (P.REPORT, "unit")],
    "Agent du courrier": [(P.VIEW, "entity"), (P.ADD, "entity")],
    "Maire": [(P.VIEW, "entity"), (P.ADD, "entity"), (P.REPORT, "entity")],
}


class Command(BaseCommand):
    help = "Create calendar rights, calendars and demo events."

    def add_arguments(self, parser):
        parser.add_argument("--entity", default="Mairie de Douala 1er")

    @transaction.atomic
    def handle(self, *args, entity: str, **options):
        hall = Entity.objects.filter(name=entity).first()
        if hall is None:
            raise CommandError(f"Entity “{entity}” not found. Run seed_correspondence_demo first.")
        for title, rights in RIGHTS.items():
            for position in Position.objects.filter(unit__entity=hall, title=title):
                for perm, scope in rights:
                    Grant.objects.get_or_create(position=position, permission=perm, scope=scope, deny=False)
        svc.install_default_categories(hall.id)
        users = {u.username: u for u in get_user_model().objects.filter(
            username__in=["sg", "technique", "etatcivil", "agent", "maire"])}
        sg = users["sg"]
        units = {u.name: u for u in Unit.objects.filter(entity=hall)}
        if not Calendar.objects.filter(entity=hall, kind=Calendar.Kind.ENTITY).exists():
            svc.create_calendar(actor=sg, entity_id=hall.id, kind="entity", name=f"Agenda de la {hall.name}",
                                color="#b45309")
        for name, color in [("Service technique", "#0f766e"), ("État civil", "#7c3aed")]:
            if name in units and not Calendar.objects.filter(entity=hall, owner_unit=units[name]).exists():
                svc.create_calendar(actor=sg, entity_id=hall.id, kind="unit", unit_id=units[name].id,
                                    name=f"Agenda — {name}", color=color)

        if Event.objects.filter(entity=hall).exists():
            self.stdout.write("Events already exist: skipped.")
        else:
            self._events(hall, users)
        self.stdout.write(self.style.SUCCESS(
            f"{hall.name}: {Calendar.objects.filter(entity=hall).count()} calendars, "
            f"{Event.objects.filter(entity=hall).count()} events."))

    def _events(self, hall, u):
        zone = tz(hall.id)
        cat = {c.code: c.id for c in EventCategory.objects.filter(entity=hall)}
        cal = {c.kind + (c.owner_unit.name if c.owner_unit_id else ""): c.id
               for c in Calendar.objects.filter(entity=hall).select_related("owner_unit")}
        today = timezone.localdate()
        # This week's Monday, or next week's once the week is mostly over, so the demo has upcoming events.
        monday = today - dt.timedelta(days=today.weekday()) + dt.timedelta(days=7 if today.weekday() >= 3 else 0)

        def at(day: int, hour: float) -> dt.datetime:
            d = monday + dt.timedelta(days=day)
            return dt.datetime.combine(d, dt.time(int(hour), int(hour % 1 * 60)), tzinfo=zone)

        def make(actor, title, day, h1, h2, **kw):
            return svc.create_event(actor=u[actor], entity_id=hall.id, title=title, start=at(day, h1), end=at(day, h2),
                                    **kw)

        everyone = [u[n].pk for n in ("technique", "etatcivil", "agent", "maire")]
        council = make("sg", "Session du conseil municipal", 3, 9, 13, calendar_id=cal["entity"],
                       category_id=cat["ceremony"], location="Salle des délibérations", participants=everyone,
                       description="Ordre du jour : budget supplémentaire, voirie, état civil.")
        for week in (0, 7, 14):
            make("sg", "Réunion de coordination des services", week + 0, 8, 9, calendar_id=cal["entity"],
                 category_id=cat["meeting"], location="Bureau du SG", participants=everyone[:3])
        make("maire", "Audience : chefs de quartier d'Akwa", 1, 10, 11.5, category_id=cat["appointment"],
             location="Cabinet du maire", participants=[u["sg"].pk])
        make("maire", "Rendez-vous médical", 2, 14, 15, visibility="private", category_id=cat["appointment"])
        make("technique", "Visite de chantier : drain de Bonanjo", 1, 9, 12,
             calendar_id=cal.get("unitService technique"), category_id=cat["travel"], location="Bonanjo")
        make("technique", "Point éclairage public", 4, 10, 11, calendar_id=cal.get("unitService technique"),
             category_id=cat["meeting"], participants=[u["agent"].pk])
        make("etatcivil", "Célébration de mariages", 5, 9, 12, calendar_id=cal.get("unitÉtat civil"),
             category_id=cat["ceremony"], location="Salle des mariages")
        make("etatcivil", "Formation : nouveau registre numérique", 9, 8, 15.5, category_id=cat["training"],
             calendar_id=cal.get("unitÉtat civil"), participants=[u["agent"].pk])
        svc.create_event(actor=u["agent"], entity_id=hall.id, title="Congé annuel", start=at(15, 0), end=at(17, 0),
                         all_day=True, category_id=cat["absence"])      # two days, end exclusive (midnight)
        make("sg", "Réception de la délégation régionale", 10, 15, 17, calendar_id=cal["entity"],
             category_id=cat["ceremony"], participants=[u["maire"].pk], tentative=True,
             externals=[{"name": "Délégation régionale du Littoral", "email": "contact@littoral.example"}])
        cancelled = make("sg", "Réunion budgétaire (reportée)", 2, 15, 16, calendar_id=cal["entity"],
                         category_id=cat["meeting"], participants=[u["technique"].pk])
        svc.cancel_event(actor=u["sg"], event=cancelled, reason="Reportée après la session du conseil.")
        svc.answer_invitation(actor=u["technique"], event=council, response="accepted")
        svc.answer_invitation(actor=u["maire"], event=council, response="accepted", comment="J'ouvrirai la séance.")
        svc.answer_invitation(actor=u["etatcivil"], event=council, response="tentative")
