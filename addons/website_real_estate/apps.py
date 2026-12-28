from omni.apps import OmniModuleConfig


class WebsiteRealEstateConfig(OmniModuleConfig):
    default = True
    name = "addons.website_real_estate"
    label = "omni_website_real_estate"
    verbose_name = "Annonces immobilières sur le site"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401
