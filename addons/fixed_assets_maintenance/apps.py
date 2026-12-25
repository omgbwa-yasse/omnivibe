from omni.apps import OmniModuleConfig


class FixedAssetsMaintenanceConfig(OmniModuleConfig):
    default = True
    name = "addons.fixed_assets_maintenance"
    label = "omni_fixed_assets_maintenance"
    verbose_name = "Fixed assets as maintenance equipment"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services as s

        bus.subscribe("asset.in_service", s.on_in_service)
        bus.subscribe("asset.disposed", s.on_disposed)
