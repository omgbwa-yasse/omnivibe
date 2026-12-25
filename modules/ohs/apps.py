from omni.apps import OmniModuleConfig


class OhsConfig(OmniModuleConfig):
    default = True
    name = "modules.ohs"
    label = "omni_ohs"
    verbose_name = "Occupational health and safety"

    def ready(self):
        super().ready()
        from . import settings  # noqa: F401 — configuration checks
        from .services.handlers import subscribe
        subscribe()             # RG13: actions follow their task (module 12)
