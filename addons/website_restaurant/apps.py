from omni.apps import OmniModuleConfig


class WebsiteRestaurantConfig(OmniModuleConfig):
    default = True
    name = "addons.website_restaurant"
    label = "omni_website_restaurant"
    verbose_name = "Restaurant en ligne"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401
