from omni.apps import OmniModuleConfig


class TaxEngineConfig(OmniModuleConfig):
    default = True
    name = "modules.tax_engine"
    label = "omni_tax_engine"
    verbose_name = "Global tax engine"

    def ready(self):
        super().ready()
        from . import settings  # noqa: F401 — configuration checks
