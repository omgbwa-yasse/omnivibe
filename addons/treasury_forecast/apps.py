from omni.apps import OmniModuleConfig


class TreasuryForecastConfig(OmniModuleConfig):
    default = True
    name = "addons.treasury_forecast"
    label = "omni_treasury_forecast"
    verbose_name = "13-week cash forecast"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
