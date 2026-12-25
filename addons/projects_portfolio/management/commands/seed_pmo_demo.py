"""Demo of the PMO add-ons: one portfolio, risks and issues, project requests (idempotent)."""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from addons.projects_intake.models import Request
from addons.projects_portfolio.models import Portfolio
from addons.projects_raid.models import Item
from modules.projects.models import Project


class Command(BaseCommand):
    help = "PMO demo data (portfolio, risks, project requests)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=1)

    def handle(self, *args, entity, **opts):
        projects = list(Project.objects.filter(entity_id=entity).exclude(status__in=["closed", "cancelled"])[:6])
        user = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
        f, _ = Portfolio.objects.get_or_create(entity_id=entity, name="Infrastructures communales",
                                               defaults={"objective": "Moderniser les équipements de la commune",
                                                         "owner": user})
        f.projects.add(*projects)
        if projects and not Item.objects.filter(project=projects[0]).exists():
            p = projects[0]
            Item.objects.create(project=p, title="Retard de livraison du fournisseur de matériaux", probability=4,
                                impact=4, owner=p.manager, response="Relancer chaque semaine ; fournisseur de secours")
            Item.objects.create(project=p, kind="issue", title="Pluies : chantier arrêté 5 jours", probability=5,
                                impact=2, owner=p.manager, response="Replanifier les travaux de terrassement")
            Item.objects.create(project=p, title="Hausse du prix du ciment", probability=2, impact=3)
        for title, need, budget in [
            ("Numérisation de l'état civil", "Registres abîmés, délivrance des actes trop lente.", 25_000_000),
            ("Éclairage solaire du marché", "Insécurité le soir, factures d'électricité élevées.", 40_000_000),
        ]:
            Request.objects.get_or_create(entity_id=entity, title=title,
                                          defaults={"need": need, "requester": user, "estimated_budget": budget})
        self.stdout.write(f"PMO : portefeuille « {f.name} » ({len(projects)} projets), risques, 2 demandes.")
