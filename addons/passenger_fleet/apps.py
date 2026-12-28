from omni.apps import OmniModuleConfig


class PassengerFleetConfig(OmniModuleConfig):
    default = True
    name = "addons.passenger_fleet"
    label = "omni_passenger_fleet"
    verbose_name = "Buses in the fleet"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from . import services  # noqa: F401 — signals
