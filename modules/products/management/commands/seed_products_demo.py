"""Demo data for module 120: catalogue rights for the demo postes and a town-hall catalogue."""
from django.core.management.base import BaseCommand, CommandError

from modules.products import permissions as P
from modules.products.models import Product, ProductCategory, UnitOfMeasure
from modules.products.services import create_product
from omni.core.models import Entity, Grant, Position

RIGHTS = {
    "Secrétaire général": P.ALL,
    "Agent du courrier": [P.VIEW, P.ADD, P.CHANGE],
    "Chef du service technique": [P.VIEW],
    "Chef de l'état civil": [P.VIEW],
    "Maire": [P.VIEW, P.VIEW_PURCHASE],
}
# code, name, kind, category, unit, sale price, purchase price
CATALOGUE = [
    ("EC-001", "Copie intégrale d'acte de naissance", "service", "services", "u", "1000", None),
    ("EC-002", "Certificat de résidence", "service", "services", "u", "2000", None),
    ("EC-003", "Légalisation de signature", "service", "services", "u", "500", None),
    ("TX-010", "Location de la salle des fêtes (journée)", "service", "services", "d", "75000", None),
    ("FO-100", "Ramette papier A4 80 g", "product", "supplies", "pack", "3500", "2800"),
    ("FO-101", "Cartouche d'encre noire", "product", "supplies", "u", "18000", "14500"),
]


class Command(BaseCommand):
    help = "Create catalogue rights for the demo postes and a demo catalogue."

    def add_arguments(self, parser):
        parser.add_argument("--entity", default="Mairie de Douala 1er")

    def handle(self, *args, entity, **options):
        hall = Entity.objects.filter(name=entity).first()
        if hall is None:
            raise CommandError(f"Entity “{entity}” not found. Run seed_correspondence_demo first.")
        for title, perms in RIGHTS.items():
            for position in Position.objects.filter(unit__entity=hall, title=title):
                for p in perms:
                    Grant.objects.get_or_create(position=position, permission=p, scope="entity", deny=False)
        sg = Position.objects.get(unit__entity=hall, title="Secrétaire général").assignments.first().user
        created = 0
        for code, name, kind, cat, unit, sale, purchase in CATALOGUE:
            if Product.objects.filter(entity=hall, code=code).exists():
                continue
            create_product(actor=sg, entity_id=hall.pk, code=code, name=name, kind=kind, sale_price=sale,
                           purchase_price=purchase,
                           category_id=ProductCategory.objects.get(entity=hall, code=cat).pk,
                           unit_id=UnitOfMeasure.objects.get(entity=hall, code=unit).pk)
            created += 1
        self.stdout.write(self.style.SUCCESS(f"{hall.name}: {created} product(s) created."))
