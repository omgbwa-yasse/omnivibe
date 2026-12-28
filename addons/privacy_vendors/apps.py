from omni.apps import OmniModuleConfig


class PrivacyVendorsConfig(OmniModuleConfig):
    default = True
    name = "addons.privacy_vendors"
    label = "omni_privacy_vendors"
    verbose_name = "Processors"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
