from omni.apps import OmniModuleConfig


class WebsiteTravelConfig(OmniModuleConfig):
    default = True
    name = "addons.website_travel"
    label = "omni_website_travel"
    verbose_name = "Voyages sur le site"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401
