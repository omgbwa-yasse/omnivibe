"""Demo of F05 (module 2): two organisation charts in one organisation (a hardware store and a shop), each with
its own apps and profiles, and profiles given to positions of the town hall.

    python manage.py seed_access_profiles_demo [--password omni-demo]
Idempotent: run it again to restore the demo."""
from __future__ import annotations

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from modules.users import profiles as prof
from modules.users.models import AccessProfile
from omni.core.activation import is_enabled, optional_modules, set_enabled_modules
from omni.core.models import Assignment, Entity, Organisation, Position, Unit

GROUP = "Groupe Ets Mbarga"
CHARTS = {
    "Quincaillerie Mbarga": {
        "code": "QUI", "apps": ["contacts", "tax_engine", "hardware_store", "stock", "sales", "purchases", "pos"],
        "units": {"Direction": {"Gérant": [("hardware_store", "admin"), ("stock", "admin"), ("sales", "admin")]},
                  "Magasin": {"Magasinier": [("stock", "manager"), ("hardware_store", "reader")],
                              "Vendeur comptoir": [("pos", "manager"), ("sales", "manager")]}},
        "people": {"Gérant": ("qui.gerant", "Joseph", "Mbarga"), "Magasinier": ("qui.magasin", "Eric", "Owona"),
                   "Vendeur comptoir": ("qui.vente", "Linda", "Abena")},
    },
    "Boutique Mbarga": {
        "code": "BOU", "apps": ["contacts", "tax_engine", "shop", "pos", "sales", "stock"],
        "units": {"Direction": {"Gérante": [("shop", "admin"), ("pos", "admin"), ("sales", "admin")]},
                  "Caisse": {"Caissière": [("pos", "manager"), ("shop", "reader")]}},
        "people": {"Gérante": ("bou.gerante", "Clarisse", "Mbarga"), "Caissière": ("bou.caisse", "Nadège", "Fouda")},
    },
}
# The town hall shares its apps by place in a single chart.
HALL = {"Agent du courrier": [("correspondence", "manager"), ("tasks", "manager")],
        "Maire": [("correspondence", "reader"), ("dashboards", "reader")]}


class Command(BaseCommand):
    help = "Demo of the access profiles: two charts in one organisation, profiles on positions."

    def add_arguments(self, parser):
        parser.add_argument("--password", default="omni-demo")

    @transaction.atomic
    def handle(self, *args, password: str, **options):
        import omni.urls  # noqa: F401, PLC0415 — fills the sector registry

        User = get_user_model()
        root = User.objects.filter(is_superuser=True).order_by("pk").first()
        if root is None:
            self.stderr.write("A superuser is needed.")
            return
        org, _ = Organisation.objects.get_or_create(name=GROUP)
        for name, spec in CHARTS.items():
            entity, _ = Entity.objects.get_or_create(organisation=org, name=name,
                                                     defaults={"code": spec["code"], "country": "CM",
                                                               "currency": "XAF"})
            apps = [a for a in spec["apps"] if a in optional_modules()]
            set_enabled_modules(actor=root, entity=entity, modules=apps)
            prof.ensure_defaults(entity.pk, [m for m in prof.module_rights() if is_enabled(m, entity.pk)])
            for unit_name, positions in spec["units"].items():
                unit, _ = Unit.objects.get_or_create(entity=entity, name=unit_name)
                for title, given in positions.items():
                    pos, _ = Position.objects.get_or_create(unit=unit, title=title)
                    login, first, last = spec["people"][title]
                    user, created = User.objects.get_or_create(username=login,
                                                               defaults={"first_name": first, "last_name": last})
                    if created:
                        user.set_password(password)
                        user.save()
                    Assignment.objects.get_or_create(user=user, position=pos)
                    self._give(root, entity, pos, given)
            self.stdout.write(f"{name}: {len(apps)} app(s), {AccessProfile.objects.filter(entity=entity).count()} "
                              "profile(s)")
        hall = Entity.objects.exclude(organisation=org).order_by("pk").first()
        if hall:
            prof.ensure_defaults(hall.pk)
            for title, given in HALL.items():
                pos = Position.objects.filter(unit__entity=hall, title=title).first()
                if pos:
                    self._give(root, hall, pos, given)
        self.stdout.write(self.style.SUCCESS(f"Done. Logins qui.gerant, bou.gerante… password « {password} »."))

    def _give(self, root, entity, pos, given):
        for module, level in given:
            p = AccessProfile.objects.filter(entity=entity, module=module, level=level, is_system=True).first()
            if p:
                prof.assign(actor=root, position=pos, profile=p)
