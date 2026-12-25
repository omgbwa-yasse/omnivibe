"""Install the idempotent defaults (defaults.py) of every loaded vertical module on every entity.

    python manage.py omni_defaults [--module rental] [--entity 3]
"""
from importlib import import_module, util

from django.apps import apps
from django.core.management.base import BaseCommand

from omni.core.models import Entity
from omni.vertical_apps import VerticalConfig


class Command(BaseCommand):
    help = "Install the default reference data of the vertical modules (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument("--module")
        parser.add_argument("--entity", type=int)

    def handle(self, *args, module=None, entity=None, **opts):
        entities = Entity.objects.filter(pk=entity) if entity else Entity.objects.all()
        for app in apps.get_app_configs():
            if not isinstance(app, VerticalConfig) or (module and app.manifest.name != module):
                continue
            if not util.find_spec(f"{app.name}.defaults"):
                continue
            defaults = import_module(f"{app.name}.defaults")
            for e in entities:
                created = defaults.install(e)
                self.stdout.write(f"{app.manifest.name} / {e}: {created} created")
