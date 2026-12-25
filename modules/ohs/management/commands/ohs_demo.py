"""Demo data of module 128 for the first entity (idempotent: does nothing when incidents exist)."""
from __future__ import annotations

import datetime as dt

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from modules.hr import interface as hr
from omni.core.models import Entity

from ... import defaults
from ... import models as m
from ...services import actions, incidents, inspections, ppe, risks


class Command(BaseCommand):
    help = "Seed OHS demo data (sites, risk register, incidents, PPE, inspection)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int)

    @transaction.atomic
    def handle(self, *args, **opts):
        e = Entity.objects.get(pk=opts["entity"]) if opts.get("entity") else Entity.objects.order_by("pk").first()
        defaults.install(e.pk)
        if m.Incident.objects.filter(entity=e).exists():
            self.stdout.write("already seeded")
            return
        site, _c = m.Site.objects.get_or_create(entity=e, code="SIEGE", defaults={
            "name": "Siège et entrepôt", "address": "Zone industrielle de Bassa, Douala"})
        dock, _c = m.Zone.objects.get_or_create(entity=e, site=site, code="QUAI",
                                                defaults={"name": "Quai de chargement"})
        office, _c = m.Zone.objects.get_or_create(entity=e, site=site, code="BUR", defaults={"name": "Bureaux"})
        cat = {c.code: c for c in m.HazardCategory.objects.filter(entity=e)}
        today = timezone.localdate()
        h1 = risks.save_hazard(actor=None, entity_id=e.pk, data={
            "site": site, "zone": dock, "category": cat["PHYS"], "activity": "Chargement des camions",
            "description": "Heurt par chariot élévateur", "exposed": 6, "severity": 4, "probability": 3,
            "existing_measures": "Allées marquées au sol", "assessed_on": today - dt.timedelta(days=200)})
        risks.save_hazard(actor=None, entity_id=e.pk, data={
            "site": site, "zone": office, "category": cat["ERGO"], "activity": "Travail sur écran",
            "description": "Troubles musculo-squelettiques", "exposed": 25, "severity": 2, "probability": 3,
            "existing_measures": "Sièges réglables", "residual_severity": 2, "residual_probability": 2,
            "assessed_on": today - dt.timedelta(days=400)})
        risks.save_hazard(actor=None, entity_id=e.pk, data={
            "site": site, "zone": dock, "category": cat["ELEC"], "activity": "Maintenance électrique",
            "description": "Électrisation au tableau général", "exposed": 2, "severity": 4, "probability": 2,
            "existing_measures": "Habilitation électrique exigée", "assessed_on": today - dt.timedelta(days=30)})
        actions.add_action(actor=None, entity_id=e.pk, hazard=h1, title="Installer des miroirs aux angles du quai",
                           kind="preventive", due_on=today + dt.timedelta(days=20))
        emps = list(hr.working_employees(e.pk)[:3])
        now = timezone.now()
        acc = incidents.report_incident(actor=None, entity_id=e.pk, kind="lost_time", site=site, zone=dock,
                                        occurred_at=now - dt.timedelta(days=12, hours=3),
                                        title="Pied écrasé par une palette",
                                        description="Une palette a glissé de la fourche lors du déchargement.",
                                        immediate_measures="Premiers soins, évacuation vers la clinique.", hazard=h1)
        if emps:
            incidents.add_victim(actor=None, incident=acc, employee=emps[0], injury="Contusion du pied",
                                 body_part="Pied droit", sick_leave_from=today - dt.timedelta(days=12),
                                 sick_leave_to=today - dt.timedelta(days=5))
            incidents.start_investigation(actor=None, incident=acc)
            incidents.save_investigation(actor=None, incident=acc, causes=[
                {"id": "c1", "label": "Chute de la palette"},
                {"id": "c2", "label": "Palette mal calée sur la fourche", "parent": "c1"},
                {"id": "c3", "label": "Chaussures de sécurité non portées", "parent": "c1"}],
                findings="Calage insuffisant et EPI non portés.")
            incidents.declare(actor=None, incident=acc, declared_on=today - dt.timedelta(days=11),
                              reference="CNPS-DLA-2026-0412")
            actions.add_action(actor=None, entity_id=e.pk, incident=acc, title="Rappel sur le port des chaussures",
                               due_on=today + dt.timedelta(days=7))
            shoes = m.PpeItem.objects.get(entity=e, code="SHOES")
            for i, emp in enumerate(emps):
                ppe.issue(actor=None, employee=emp, item=shoes, size="42",
                          issued_on=today - dt.timedelta(days=350 + i * 10))
            ppe.issue(actor=None, employee=emps[0], item=m.PpeItem.objects.get(entity=e, code="VEST"), size="L")
        incidents.report_incident(actor=None, entity_id=e.pk, kind="near_miss", site=site, zone=office,
                                  occurred_at=now - dt.timedelta(days=3), title="Câble en travers du couloir",
                                  description="Une personne a trébuché sans tomber.")
        tpl = m.InspectionTemplate.objects.get(entity=e, code="GENERAL")
        x = inspections.plan(actor=None, entity_id=e.pk, site=site, template=tpl,
                             planned_on=today - dt.timedelta(days=2))
        answers = {it["code"]: "ok" for it in tpl.items}
        answers["extinguishers"] = "ko"
        inspections.record(actor=None, inspection=x, answers=answers, notes="Extincteur du quai périmé.")
        inspections.plan(actor=None, entity_id=e.pk, site=site, template=tpl, planned_on=today + dt.timedelta(days=30))
        self.stdout.write("ohs demo seeded")
