from omni.apps import OmniModuleConfig


class FleetDriverAppConfig(OmniModuleConfig):
    default = True
    name = "addons.fleet_driver_app"
    label = "omni_fleet_driver_app"
    verbose_name = "Offline driver app"

    def ready(self):
        super().ready()
        from .services import register
        register()
