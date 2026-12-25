from omni.apps import OmniModuleConfig


class LocalizationConfig(OmniModuleConfig):
    default = True
    name = "modules.localization"
    label = "omni_localization"
    verbose_name = "Localization"

    def ready(self):
        super().ready()
        from . import settings  # noqa: F401 — configuration checks C01–C02
