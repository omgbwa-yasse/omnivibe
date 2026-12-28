from omni.apps import OmniModuleConfig


class ShiftsMarketplaceConfig(OmniModuleConfig):
    default = True
    name = "addons.shifts_marketplace"
    label = "omni_shifts_marketplace"
    verbose_name = "Shift marketplace"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
