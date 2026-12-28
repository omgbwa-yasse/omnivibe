from omni.apps import OmniModuleConfig


class TaxWithholdingConfig(OmniModuleConfig):
    default = True
    name = "addons.tax_withholding"
    label = "omni_tax_withholding"
    verbose_name = "Withholding taxes"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
