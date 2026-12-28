from omni.apps import OmniModuleConfig


class MarketingLandingPagesConfig(OmniModuleConfig):
    default = True
    name = "addons.marketing_landing_pages"
    label = "omni_marketing_landing_pages"
    verbose_name = "Landing pages"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from . import services  # noqa: F401 — signals
