from omni.apps import OmniModuleConfig


class WebsiteShopConfig(OmniModuleConfig):
    default = True
    name = "addons.website_shop"
    label = "omni_website_shop"
    verbose_name = "Boutique en ligne"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401
