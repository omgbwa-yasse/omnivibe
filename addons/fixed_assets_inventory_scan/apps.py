from omni.apps import OmniModuleConfig


class FixedAssetsInventoryScanConfig(OmniModuleConfig):
    default = True
    name = "addons.fixed_assets_inventory_scan"
    label = "omni_fixed_assets_inventory_scan"
    verbose_name = "Asset inventory by scan"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})

