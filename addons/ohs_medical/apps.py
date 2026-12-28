from omni.apps import OmniModuleConfig


class OhsMedicalConfig(OmniModuleConfig):
    default = True
    name = "addons.ohs_medical"
    label = "omni_ohs_medical"
    verbose_name = "Occupational medicine"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
