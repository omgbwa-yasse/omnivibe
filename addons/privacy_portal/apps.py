from omni.apps import OmniModuleConfig


class PrivacyPortalConfig(OmniModuleConfig):
    default = True
    name = "addons.privacy_portal"
    label = "omni_privacy_portal"
    verbose_name = "Data requests online"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from . import services
        services.register()
