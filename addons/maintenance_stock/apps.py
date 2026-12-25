from omni.apps import OmniModuleConfig


class MaintenanceStockConfig(OmniModuleConfig):
    default = True
    name = "addons.maintenance_stock"
    label = "omni_maintenance_stock"
    verbose_name = "Spare parts from stock"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services as s

        bus.subscribe("maintenance.work_order_completed", s.on_completed)
