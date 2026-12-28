from omni.apps import OmniModuleConfig


class WebsiteCrmConfig(OmniModuleConfig):
    default = True
    name = "addons.website_crm"
    label = "omni_website_crm"
    verbose_name = "Site web vers CRM"

    def ready(self):
        super().ready()
        from .handlers import register

        register()
