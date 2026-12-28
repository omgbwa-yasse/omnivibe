from omni.apps import OmniModuleConfig


class PrivacyConsentsConfig(OmniModuleConfig):
    default = True
    name = "addons.privacy_consents"
    label = "omni_privacy_consents"
    verbose_name = "Consents"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from omni.events import bus

        from . import services

        bus.subscribe("privacy.request_answered", services.on_request_answered)
