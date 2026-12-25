"""Demo of the customer portal: a contact with an address, a number and an amount to pay (idempotent)."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from modules.contacts.models.contact import Contact
from modules.payments import services as payments
from modules.payments.models import Payment

EMAIL = "famille.essomba@example.org"


class Command(BaseCommand):
    help = "Crée un client de démonstration pour l'espace client (portail)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=1)

    def handle(self, *args, entity, **options):
        admin = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
        c = Contact.objects.filter(entity_id=entity, email=EMAIL).first()
        if c is None:
            c = Contact(entity_id=entity, name="Famille Essomba", email=EMAIL, phone="+237 677 12 34 56",
                        city="Douala", created_by=admin)
            c.refresh_search_keys()
            c.save()
        if not Payment.objects.filter(party=c, status="pending").exists():
            payments.request_payment(entity_id=entity, amount=Decimal("35000"), method_code="mobile_money",
                                     actor=admin, party_id=c.pk, source="portal", source_ref="demo",
                                     label="Frais de scolarité — 2e trimestre")
        self._booking(entity)
        self._tenant(entity)
        self.stdout.write(f"Pages publiques : /booking/{entity}/billetterie, /booking/{entity}/rendez-vous, "
                          f"/booking/{entity}/voyages")
        self.stdout.write(f"Espace client : http://localhost:3000/customer-portal/{entity} — {EMAIL}")

    def _booking(self, entity: int) -> None:
        """Demo services without a provider cannot be booked: link them to the entity's active providers."""
        from django.apps import apps
        if not apps.is_installed("modules.appointments"):
            return
        from modules.appointments.models import BookableService, Provider
        providers = list(Provider.objects.filter(entity_id=entity, is_active=True))
        for svc in BookableService.objects.filter(entity_id=entity, is_active=True, providers__isnull=True):
            svc.providers.add(*providers)

    def _tenant(self, entity: int) -> None:
        """A demo tenant needs an address to sign in to the customer space."""
        from django.apps import apps
        if not apps.is_installed("modules.property_rental"):
            return
        from modules.property_rental.models import Lease
        lease = Lease.objects.filter(entity_id=entity, status__in=["active", "notice"], tenant__kind="person",
                                     tenant__email="").select_related("tenant").order_by("pk").first()
        if lease and not Contact.objects.filter(entity_id=entity, email="locataire.demo@example.org").exists():
            Contact.objects.filter(pk=lease.tenant_id).update(email="locataire.demo@example.org")
            self.stdout.write(f"Locataire de démo : {lease.tenant.name} — locataire.demo@example.org")
