from omni.apps import OmniModuleConfig


class MarketingSocialPublishConfig(OmniModuleConfig):
    default = True
    name = "addons.marketing_social_publish"
    label = "omni_marketing_social_publish"
    verbose_name = "Social networks"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from addons.communication_meta import services as meta

        from . import services  # signals

        if services.on_change not in meta.CHANGE_HANDLERS:
            meta.CHANGE_HANDLERS.append(services.on_change)
