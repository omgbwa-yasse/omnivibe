from omni.apps import OmniModuleConfig


class MaintenanceIotConfig(OmniModuleConfig):
    default = True
    name = "addons.maintenance_iot"
    label = "omni_maintenance_iot"
    verbose_name = "Automatic meter readings"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
