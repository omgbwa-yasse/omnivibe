from omni.apps import OmniModuleConfig


class RentalGpsConfig(OmniModuleConfig):
    default = True
    name = "addons.rental_gps"
    label = "omni_rental_gps"
    verbose_name = "Rental GPS trackers"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from . import services  # noqa: F401 — signals
