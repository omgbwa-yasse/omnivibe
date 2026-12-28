from omni.apps import OmniModuleConfig


class OhsChemicalsConfig(OmniModuleConfig):
    default = True
    name = "addons.ohs_chemicals"
    label = "omni_ohs_chemicals"
    verbose_name = "Chemicals and SDS"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
