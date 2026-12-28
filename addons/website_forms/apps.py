from omni.apps import OmniModuleConfig


class WebsiteFormsConfig(OmniModuleConfig):
    default = True
    name = "addons.website_forms"
    label = "omni_website_forms"
    verbose_name = "Formulaires sur le site"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401 — registers the « form » block and its POST handler
