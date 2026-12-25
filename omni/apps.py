"""AppConfig de base de tous les modules Omni.

Chaque module est une app Django standard (models, admin, migrations, tests).
Au démarrage, `ready()` lit le omni_manifest.yaml de l'app et déclare ses événements
sur le bus, ce qui rend le manifeste et le code indissociables.
"""
from pathlib import Path

from django.apps import AppConfig

from omni.events import bus
from omni.registry import load_manifest


class OmniModuleConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    manifest = None

    def ready(self):
        self.manifest = load_manifest(Path(self.path) / "omni_manifest.yaml")
        emits = self.manifest.events.get("emits", [])
        if emits:
            bus.declare(self.manifest.name, emits)
