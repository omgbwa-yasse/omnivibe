from omni.apps import OmniModuleConfig


class WebsiteHotelConfig(OmniModuleConfig):
    default = True
    name = "addons.website_hotel"
    label = "omni_website_hotel"
    verbose_name = "Réservation d'hôtel en ligne"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401
