from omni.apps import OmniModuleConfig


class WebsiteCinemaConfig(OmniModuleConfig):
    default = True
    name = "addons.website_cinema"
    label = "omni_website_cinema"
    verbose_name = "Billetterie de cinéma en ligne"

    def ready(self):
        super().ready()
        from . import blocks, services  # noqa: F401

        services.register()
