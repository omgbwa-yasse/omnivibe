"""Demo data of the commercial modules: 142 CRM, 24 Marketing, 73 Communication.

    python manage.py seed_commercial_demo [--entity 1]

Idempotent: a module that already has data in the entity is skipped. Records go through each module's
services and workflows, so numbering, scoring, assignment, rules and states are the real ones."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from omni.core.models import Entity

D = Decimal


class Command(BaseCommand):
    help = "Seed CRM, marketing and communication demo data (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=0)

    def handle(self, *args, entity: int = 0, **opts):
        self.e = Entity.objects.get(pk=entity) if entity else Entity.objects.order_by("pk").first()
        self.u = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
        self.today = timezone.localdate()
        from omni.core.activation import set_enabled_modules

        wanted = [n for n in ("crm", "marketing", "communication") if apps.is_installed(f"modules.{n}")]
        if self.e.enabled_modules and set(wanted) - set(self.e.enabled_modules):
            set_enabled_modules(actor=self.u, entity=self.e, modules=sorted({*self.e.enabled_modules, *wanted}))
        for name in ("crm", "marketing", "communication"):
            if apps.is_installed(f"modules.{name}"):
                with transaction.atomic():
                    done = getattr(self, name)()
                self.stdout.write(f"{name}: {'ok' if done else 'already seeded, skipped'}")
        if apps.is_installed("addons.communication_meta"):
            from addons.communication_meta.demo import seed

            if self.e.enabled_modules and "communication_meta" not in self.e.enabled_modules:
                set_enabled_modules(actor=self.u, entity=self.e, modules=sorted({*self.e.enabled_modules,
                                                                                  "communication_meta"}))
            with transaction.atomic():
                done = seed(self.e, self.u)
            self.stdout.write(f"communication_meta: {'ok' if done else 'already seeded, skipped'}")
        if apps.is_installed("addons.marketing_social_publish"):
            from addons.marketing_social_publish.demo import seed as seed_social
            from omni.core.activation import is_enabled

            if not is_enabled("marketing_social_publish", self.e.pk):
                set_enabled_modules(actor=self.u, entity=self.e, modules=sorted({*self.e.enabled_modules,
                                                                                  "marketing_social_publish"}))
            with transaction.atomic():
                done = seed_social(self.e, self.u)
            self.stdout.write(f"marketing_social_publish: {'ok' if done else 'nothing to do, skipped'}")

    def _contact(self, name: str, kind: str = "person", **kw):
        from modules.contacts.models import Contact

        c = Contact.objects.filter(entity=self.e, name=name).first()
        if c is None:
            c = Contact(entity=self.e, name=name, kind=kind, created_by=self.u, **kw)
            c.refresh_search_keys()
            c.save()
        return c

    # ── 142 CRM ───────────────────────────────────────────────────────────────────────────────
    def crm(self) -> bool:
        from modules.crm import defaults
        from modules.crm import services as s
        from modules.crm.models import (
            Activity,
            ActivityType,
            CaptureForm,
            Lead,
            LeadSource,
            LostReason,
            Opportunity,
            OpportunityLine,
            SalesTarget,
            SalesTeam,
            Sequence,
            Stage,
            TeamMember,
            Territory,
        )
        from modules.crm.workflows import activity_flow, lead_flow, opportunity_flow
        from omni.vertical import assign_number

        if Lead.objects.filter(entity=self.e).exists():
            return False
        defaults.install(self.e)
        dla = Territory.objects.create(entity=self.e, code="littoral", name="Littoral", countries=[],
                                       cities=["Douala", "Edéa", "Limbé"])
        yde = Territory.objects.create(entity=self.e, code="centre", name="Centre", cities=["Yaoundé", "Mbalmayo"])
        nat = Territory.objects.create(entity=self.e, code="national", name="National", countries=["CM"])
        t_dla = SalesTeam.objects.create(entity=self.e, code="dla", name="Équipe Douala", territory=dla,
                                         leader=self.u)
        t_yde = SalesTeam.objects.create(entity=self.e, code="yde", name="Équipe Yaoundé", territory=yde)
        SalesTeam.objects.create(entity=self.e, code="grands_comptes", name="Grands comptes", territory=nat,
                                 assignment="manual")
        users = list(get_user_model().objects.filter(is_active=True).order_by("pk")[:4]) or [self.u]
        for i, user in enumerate(users):
            TeamMember.objects.get_or_create(entity=self.e, team=t_dla if i % 2 == 0 else t_yde, user=user,
                                             defaults={"weight": 2 if i == 0 else 1})
        acme = self._contact("Brasseries du Littoral SA", "company", email="contact@brasseries-littoral.cm",
                             city="Douala", country="CM")
        s.remember_domain(acme, "contact@brasseries-littoral.cm")
        sources = dict(LeadSource.objects.filter(entity=self.e).values_list("code", "pk"))
        leads = [
            ("Équipement informatique du siège", "Marie Ngo", "Directrice administrative", "Brasseries du Littoral SA",
             "marie.ngo@brasseries-littoral.cm", "699112233", "Douala", "referral", "8500000"),
            ("Logiciel de gestion de flotte", "Jean Fotso", "Directeur général", "Transports Fotso & Fils",
             "jfotso@transfotso.cm", "677445566", "Douala", "event", "4200000"),
            ("Formation des agents", "Aline Mballa", "Responsable RH", "Clinique de l'Espoir",
             "a.mballa@clinique-espoir.cm", "655778899", "Yaoundé", "web", "1500000"),
            ("Renouvellement des licences", "Paul Etoa", "Chef informatique", "Mairie de Mbalmayo",
             "p.etoa@mbalmayo.cm", "690001122", "Mbalmayo", "phone", "2300000"),
            ("Demande de devis site web", "Kevin Tchoua", "", "", "kevin.tchoua@gmail.com", "", "Douala", "social",
             "0"),
            ("Projet ERP groupe", "Sandrine Bilong", "Directrice financière", "Groupe Bilong Industries",
             "s.bilong@bilong-industries.cm", "699887766", "Yaoundé", "partner", "25000000"),
            ("Caisse enregistreuse", "Hervé Nkoulou", "Gérant", "Supermarché Nkoulou", "herve@nkoulou.cm",
             "671234567", "Edéa", "campaign", "900000"),
            ("Équipement informatique (doublon)", "Marie Ngo", "", "Brasseries du Littoral SA",
             "MARIE.NGO@brasseries-littoral.cm", "", "Douala", "web", "0"),
        ]
        made = []
        for title, name, job, company, email, phone, city, src, rev in leads:
            made.append(s.create_lead(entity_id=self.e.pk, title=title, actor=self.u, contact_name=name,
                                      job_title=job, company_name=company, email=email, phone=phone, city=city,
                                      country="CM", source_id=sources.get(src), expected_revenue=D(rev),
                                      campaign_ref="NOEL2026" if src == "campaign" else "", consent=True))
        call, meeting = (ActivityType.objects.get(entity=self.e, code=c) for c in ("call", "meeting"))
        act = Activity.objects.create(entity=self.e, type=call, subject="Appel de découverte", due_on=self.today,
                                      lead=made[1], owner=made[1].owner, created_by=self.u)
        activity_flow.run(act, "done", actor=self.u, data={"outcome": "Besoin confirmé, rendez-vous à fixer"})
        lead_flow.run(Lead.objects.get(pk=made[4].pk), "disqualify", actor=self.u,
                      data={"reason": "Particulier, hors cible"})
        s.enroll(Lead.objects.get(pk=made[2].pk), self.u, {"sequence_id": Sequence.objects.get(
            entity=self.e, code="relance3").pk})
        for ld in (made[0], made[1], made[3], made[5]):
            ld = Lead.objects.get(pk=ld.pk)
            lead_flow.run(ld, "qualify", actor=self.u)
            lead_flow.run(Lead.objects.get(pk=ld.pk), "convert", actor=self.u, data={"ignore_duplicate": True})
        st = {x.code: x for x in Stage.objects.filter(entity=self.e, pipeline__code="sales")}
        opps = {o.lead_id: o for o in Opportunity.objects.filter(entity=self.e)}
        o_brass, o_fotso, o_etoa, o_bilong = (opps[made[i].pk] for i in (0, 1, 3, 5))
        OpportunityLine.objects.create(entity=self.e, opportunity=o_brass, label="Ordinateurs portables",
                                       quantity=D("25"), unit_price=D("320000"), subtotal=D("8000000"))
        OpportunityLine.objects.create(entity=self.e, opportunity=o_brass, label="Installation et formation",
                                       quantity=D("1"), unit_price=D("500000"), subtotal=D("500000"))
        s.move_stage(Opportunity.objects.get(pk=o_brass.pk), self.u, {"stage_id": st["proposal"].pk})
        s.move_stage(Opportunity.objects.get(pk=o_bilong.pk), self.u, {"stage_id": st["qualified"].pk})
        s.move_stage(Opportunity.objects.get(pk=o_bilong.pk), self.u, {"stage_id": st["negotiation"].pk})
        Activity.objects.create(entity=self.e, type=meeting, subject="Présentation de la solution au comité",
                                due_on=self.today + dt.timedelta(days=4), opportunity=o_bilong,
                                owner=o_bilong.owner, created_by=self.u)
        opportunity_flow.run(Opportunity.objects.get(pk=o_etoa.pk), "win", actor=self.u)
        opportunity_flow.run(Opportunity.objects.get(pk=o_fotso.pk), "lose", actor=self.u, data={
            "reason": "Budget gelé jusqu'en 2027",
            "lost_reason_id": LostReason.objects.get(entity=self.e, code="budget").pk})
        stalled = Opportunity(entity=self.e, name="Maintenance annuelle des serveurs", account=acme,
                              pipeline=st["proposal"].pipeline, stage=st["proposal"], amount=D("3600000"),
                              owner=self.u, created_by=self.u)
        s.validate_opportunity(stalled)
        s.prepare_opportunity(stalled, True)
        assign_number(stalled, module="crm", setting="numbering.opportunity_pattern", name="opportunity")
        stalled.save()
        Opportunity.objects.filter(pk=stalled.pk).update(stage_changed_at=timezone.now() - dt.timedelta(days=21))
        s.mark_stalled(self.e.pk)
        owners = get_user_model().objects.filter(pk__in=Opportunity.objects.filter(entity=self.e).values("owner_id"))
        for user in owners:
            SalesTarget.objects.get_or_create(entity=self.e, user=user, team=None, year=self.today.year,
                                              month=self.today.month, defaults={"amount": D("10000000")})
        s.refresh_targets(self.e.pk)
        CaptureForm.objects.create(entity=self.e, code="contact_site", name="Formulaire de contact du site",
                                   fields_spec=["contact_name", "email", "phone", "company_name", "description"],
                                   source_id=sources.get("web"), team=t_dla,
                                   thanks_message="Merci ! Un conseiller vous rappelle sous 24 h.")
        return True

    # ── 24 Marketing and 73 Communication (filled when the modules exist) ──────────────────────
    def marketing(self) -> bool:
        from modules.marketing.demo import seed

        return seed(self.e, self.u)

    def communication(self) -> bool:
        from modules.communication.demo import seed

        return seed(self.e, self.u)
