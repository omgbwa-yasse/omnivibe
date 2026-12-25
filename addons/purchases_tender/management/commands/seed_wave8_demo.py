"""Demo data for the wave 8 add-ons (price lists, supplier tender, vehicle servicing, project analytics, task due
dates in the calendar). Idempotent: run it again, nothing is duplicated."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management.base import BaseCommand
from django.db import transaction

ADDONS = ["sales_pricelists", "purchases_tender", "maintenance_stock", "fleet_maintenance", "analytic_projects",
          "tasks_calendar", "hr_org_chart"]
PARENTS = ["sales", "purchases", "maintenance", "stock", "fleet", "analytic", "projects", "tasks", "calendar", "hr"]


class Command(BaseCommand):
    help = "Fill the demo entity with data for the wave 8 add-ons."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=1)

    def handle(self, *args, entity, **opts):
        from omni.core.models import Entity

        ent = Entity.objects.get(pk=entity)
        root = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
        if ent.enabled_modules:
            ent.enabled_modules = sorted(set(ent.enabled_modules) | set(ADDONS) | set(PARENTS))
            ent.save(update_fields=["enabled_modules"])
        out = {}
        for step in (self.pricelists, self.tender, self.fleet, self.analytic, self.calendar):
            try:
                with transaction.atomic():
                    out[step.__name__] = step(ent, root)
            except (ValidationError, PermissionDenied, LookupError, ValueError) as e:
                out[step.__name__] = f"ignoré : {e}"
        for k, v in out.items():
            self.stdout.write(f"{k}: {v}")

    def pricelists(self, ent, root):
        from addons.sales_pricelists import services as s
        from addons.sales_pricelists.models import Item, PriceList
        from modules.contacts.models import Contact
        from modules.products.models import Product

        if PriceList.objects.filter(entity=ent).exists():
            return "déjà fait"
        public = PriceList.objects.create(entity=ent, name="Tarif public", is_default=True)
        Item.objects.create(pricelist=public, product=None, min_quantity=50, discount_percent=Decimal("5"))
        gros = PriceList.objects.create(entity=ent, name="Grossistes")
        Item.objects.create(pricelist=gros, product=None, min_quantity=1, discount_percent=Decimal("10"))
        p = Product.objects.filter(entity=ent).order_by("pk").first()
        if p and p.sale_price:
            Item.objects.create(pricelist=gros, product=p, min_quantity=100, price=(p.sale_price * Decimal("0.8")))
        firms = list(Contact.objects.filter(entity=ent, kind="company").order_by("pk")[:2])
        s.assign(gros, [c.pk for c in firms])
        return f"2 listes, {len(firms)} client(s) grossiste(s)"

    def tender(self, ent, root):
        from addons.purchases_tender import services as s
        from addons.purchases_tender.models import Tender
        from modules.contacts.models import Contact

        if Tender.objects.filter(entity=ent).exists():
            return "déjà fait"
        sups = list(Contact.objects.filter(entity=ent, kind="company").order_by("pk")[:3])
        if len(sups) < 2:
            return "pas assez de fournisseurs"
        t = s.create(entity_id=ent.pk, actor=root, title="Fournitures pour la réhabilitation du marché")
        lines = [s.add_line(t, {"label": lbl, "quantity": q})
                 for lbl, q in (("Ciment CPJ 42,5 (sac 50 kg)", "300"), ("Fer à béton HA 10", "120"),
                                ("Tôle bac alu 6/10", "80"))]
        for sup in sups:
            s.invite(t, sup.pk)
        s.open_tender(t, root)
        for sup, factor, days in zip(sups[:2], (Decimal("1"), Decimal("0.94")), (7, 12), strict=False):
            base = (Decimal("5200"), Decimal("6800"), Decimal("9500"))
            s.record_bid(t, {"supplier": sup.pk, "lead_days": str(days),
                             **{f"price_{ln.pk}": str((b * factor).quantize(Decimal("1"))) for ln, b in zip(lines, base,
                                                                                                         strict=True)}})
        return f"{t.number} : {len(sups)} fournisseurs consultés, 2 offres reçues"

    def fleet(self, ent, root):
        from addons.fleet_maintenance import services as s

        due = s.rows(ent.pk)["due"]
        from modules.fleet.models import Service
        made = [s.order_for(Service.objects.get(pk=d["id"])).work_order.number for d in due[:3]]
        return f"{len(made)} ordre(s) de travail : {', '.join(made) or '—'}"

    def analytic(self, ent, root):
        from addons.analytic_projects import services as s

        return f"{s.sync(ent.pk)} section(s) de projet"

    def calendar(self, ent, root):
        from addons.tasks_calendar import services as s

        return f"{s.sync(ent.pk)} échéance(s) dans les agendas"
