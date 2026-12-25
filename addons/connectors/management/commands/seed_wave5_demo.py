"""Demo of wave 5 on an entity: every connector set up with its demo provider."""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Set up the wave 5 connectors (demo providers) on an entity."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=1)
        parser.add_argument("--user", default="admin")

    def handle(self, *args, entity, user, **options):
        from decimal import Decimal

        from addons.aml_sanctions_feed import services as aml
        from addons.calendar_sync import services as cal
        from addons.hotel_channel_manager import services as hcm
        from addons.treasury_bank_feeds import services as feeds
        from addons.workflows_connectors import services as wfc
        from modules.freight_forwarding.models import Declaration, DeclarationLine, Shipment
        from modules.hotel.models import RoomType
        from modules.treasury.models import CashAccount

        u = get_user_model().objects.get(username=user)
        out = []
        out.append(f"listes : {[x.entries for x in aml.update_entity(entity, actor=u)]}")
        for rt in RoomType.objects.filter(entity_id=entity):
            hcm.save_mapping(u, entity, {"room_type": rt.pk, "external_room": rt.code.upper(),
                                         "external_rate": "STANDARD", "markup": "10"})
        out.append(f"hôtel : {hcm.sync(entity)}")
        if not Declaration.objects.filter(entity_id=entity, status="draft").exists():
            ship = Shipment.objects.filter(entity_id=entity).order_by("-pk").first()
            if ship:
                d = Declaration.objects.create(entity_id=entity, shipment=ship, regime="IM4", created_by=u)
                DeclarationLine.objects.create(entity_id=entity, declaration=d, hs_code="85171300",
                                               description="Téléphones portables", origin_country="CN",
                                               customs_value=Decimal("2500000"), duty_rate=Decimal("10"),
                                               vat_rate=Decimal("19.25"), other_taxes_rate=Decimal("2"))
                out.append(f"déclaration brouillon sur {ship.number}")
        bank = CashAccount.objects.filter(entity_id=entity, kind="bank", closed_at__isnull=True).first()
        if bank:
            feeds.link(u, bank.pk, {})
            out.append(f"banque : {feeds.fetch_now(u, bank.pk)}")
        cal.connect(u, entity)
        cal.demo_add(u, entity, {"title": "Déjeuner avec le banquier", "in_days": 2, "hour": 12})
        out.append(f"agenda : {cal.sync_mine(u, entity)}")
        wfc.save_hook(u, entity, {"code": "site-web", "name": "Formulaire de contact du site"})
        if not wfc.OutboundAction.objects.filter(entity_id=entity).exists():
            wfc.save_action(u, entity, {"name": "Alerte Slack des demandes web", "event": wfc.EVENT, "preset": "slack",
                                        "url": "https://hooks.slack.com/services/DEMO/DEMO/demo",
                                        "template": "Nouvelle demande du site : {subject} ({email})"})
        for line in out:
            self.stdout.write(line)
