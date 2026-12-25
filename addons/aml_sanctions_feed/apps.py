from omni.apps import OmniModuleConfig


class AmlSanctionsFeedConfig(OmniModuleConfig):
    default = True
    name = "addons.aml_sanctions_feed"
    label = "omni_aml_sanctions_feed"
    verbose_name = "Sanctions lists feed"

    def ready(self):
        super().ready()
        from .services import register
        register()
