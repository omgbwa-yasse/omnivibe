from omni.apps import OmniModuleConfig


class GarageAppointmentsConfig(OmniModuleConfig):
    default = True
    name = "addons.garage_appointments"
    label = "omni_garage_appointments"
    verbose_name = "Online garage appointments"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from . import services
        services.register()
