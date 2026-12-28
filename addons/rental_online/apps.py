from omni.apps import OmniModuleConfig


class RentalOnlineConfig(OmniModuleConfig):
    default = True
    name = "addons.rental_online"
    label = "omni_rental_online"
    verbose_name = "Online car rental"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from . import services
        services.register()
