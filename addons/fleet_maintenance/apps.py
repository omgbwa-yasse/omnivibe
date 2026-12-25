from omni.apps import OmniModuleConfig


class FleetMaintenanceConfig(OmniModuleConfig):
    default = True
    name = "addons.fleet_maintenance"
    label = "omni_fleet_maintenance"
    verbose_name = "Vehicle servicing in maintenance"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services as s

        bus.subscribe("fleet.service_due", s.on_due)
        bus.subscribe("maintenance.work_order_validated", s.on_validated)
        bus.subscribe("maintenance.work_order_cancelled", s.on_cancelled)
