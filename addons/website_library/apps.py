from omni.apps import OmniModuleConfig


class WebsiteLibraryConfig(OmniModuleConfig):
    default = True
    name = "addons.website_library"
    label = "omni_website_library"
    verbose_name = "Catalogue de bibliothèque sur le site"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401
