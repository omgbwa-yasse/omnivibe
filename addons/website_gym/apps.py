from omni.apps import OmniModuleConfig


class WebsiteGymConfig(OmniModuleConfig):
    default = True
    name = "addons.website_gym"
    label = "omni_website_gym"
    verbose_name = "Planning des cours sur le site"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401
