from omni.apps import OmniModuleConfig


class WebsiteRentalConfig(OmniModuleConfig):
    default = True
    name = "addons.website_rental"
    label = "omni_website_rental"
    verbose_name = "Location de véhicules sur le site"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401
