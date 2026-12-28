from omni.apps import OmniModuleConfig


class QualitySuppliersConfig(OmniModuleConfig):
    default = True
    name = "addons.quality_suppliers"
    label = "omni_quality_suppliers"
    verbose_name = "Supplier quality"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
