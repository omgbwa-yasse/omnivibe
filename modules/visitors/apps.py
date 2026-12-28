from omni.apps import OmniModuleConfig


class VisitorsConfig(OmniModuleConfig):
    default = True
    name = "modules.visitors"
    label = "omni_visitors"
    verbose_name = "Visitors"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from . import services  # noqa: F401 — signals
