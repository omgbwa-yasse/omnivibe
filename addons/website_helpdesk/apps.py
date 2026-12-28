from omni.apps import OmniModuleConfig


class WebsiteHelpdeskConfig(OmniModuleConfig):
    default = True
    name = "addons.website_helpdesk"
    label = "omni_website_helpdesk"
    verbose_name = "Support client sur le site"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401
