from omni.apps import OmniModuleConfig


class WebsitePortalConfig(OmniModuleConfig):
    default = True
    name = "addons.website_portal"
    label = "omni_website_portal"
    verbose_name = "Espace client sur le site"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401
        from .services import register

        register()
