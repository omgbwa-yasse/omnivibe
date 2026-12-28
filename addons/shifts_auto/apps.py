from omni.apps import OmniModuleConfig


class ShiftsAutoConfig(OmniModuleConfig):
    default = True
    name = "addons.shifts_auto"
    label = "omni_shifts_auto"
    verbose_name = "Automatic shift planning"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
