from omni.apps import OmniModuleConfig


class HistoricalArchivesDigitizationConfig(OmniModuleConfig):
    default = True
    name = "addons.historical_archives_digitization"
    label = "omni_historical_archives_digitization"
    verbose_name = "Chaîne de numérisation"

    def ready(self):
        super().ready()
        from . import services
        services.register()
