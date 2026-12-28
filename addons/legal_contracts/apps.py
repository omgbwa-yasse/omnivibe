from omni.apps import OmniModuleConfig


class LegalContractsConfig(OmniModuleConfig):
    default = True
    name = "addons.legal_contracts"
    label = "omni_legal_contracts"
    verbose_name = "Contracts in matters"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
