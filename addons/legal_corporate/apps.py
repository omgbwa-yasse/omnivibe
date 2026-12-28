from omni.apps import OmniModuleConfig


class LegalCorporateConfig(OmniModuleConfig):
    default = True
    name = "addons.legal_corporate"
    label = "omni_legal_corporate"
    verbose_name = "Corporate secretariat"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
