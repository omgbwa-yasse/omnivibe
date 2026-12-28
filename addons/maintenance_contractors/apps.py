from omni.apps import OmniModuleConfig


class MaintenanceContractorsConfig(OmniModuleConfig):
    default = True
    name = "addons.maintenance_contractors"
    label = "omni_maintenance_contractors"
    verbose_name = "Maintenance contractors"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
