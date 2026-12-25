from omni.apps import OmniModuleConfig


class OhsMaintenanceConfig(OmniModuleConfig):
    default = True
    name = "addons.ohs_maintenance"
    label = "omni_ohs_maintenance"
    verbose_name = "Hazards to maintenance work orders"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services as s

        bus.subscribe("ohs.incident_reported", s.on_incident)
