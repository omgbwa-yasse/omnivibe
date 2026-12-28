from omni.apps import OmniModuleConfig


class GarageInsuranceConfig(OmniModuleConfig):
    default = True
    name = "addons.garage_insurance"
    label = "omni_garage_insurance"
    verbose_name = "Insurance claims"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from omni.events import bus

        from . import services

        bus.subscribe("garage.order.delivered", services.on_delivered)
