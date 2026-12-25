"""AppConfig of the vertical modules (kept apart from omni.vertical, which imports models)."""
from importlib import import_module, util

from omni.apps import OmniModuleConfig


class VerticalConfig(OmniModuleConfig):
    """Loads the module's resources (REGISTRY, events), configuration checks, and installs the
    module's idempotent defaults (defaults.py) on every new entity (T11)."""

    def ready(self):
        super().ready()
        for part in ("settings", "urls", "handlers"):
            if util.find_spec(f"{self.name}.{part}"):
                import_module(f"{self.name}.{part}")
        if util.find_spec(f"{self.name}.defaults"):
            from django.db.models.signals import post_save

            from omni.core.models import Entity
            defaults = import_module(f"{self.name}.defaults")

            def _install(sender, instance, created, **kw):
                if created and not kw.get("raw"):
                    defaults.install(instance)
            post_save.connect(_install, sender=Entity, weak=False, dispatch_uid=f"{self.name}.defaults")
