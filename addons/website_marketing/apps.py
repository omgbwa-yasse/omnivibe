from omni.apps import OmniModuleConfig


class WebsiteMarketingConfig(OmniModuleConfig):
    default = True
    name = "addons.website_marketing"
    label = "omni_website_marketing"
    verbose_name = "Newsletter sur le site"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401
