from omni.apps import OmniModuleConfig


class LegalAccountingConfig(OmniModuleConfig):
    default = True
    name = "addons.legal_accounting"
    label = "omni_legal_accounting"
    verbose_name = "Provisions to accounting"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from omni.events import bus

        from . import services

        bus.subscribe("legal.provision_changed", services.on_provision_changed)
