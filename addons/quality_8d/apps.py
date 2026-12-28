from omni.apps import OmniModuleConfig


class Quality8dConfig(OmniModuleConfig):
    default = True
    name = "addons.quality_8d"
    label = "omni_quality_8d"
    verbose_name = "8D problem solving"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
