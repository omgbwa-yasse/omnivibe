from omni.apps import OmniModuleConfig


class StudioPortalConfig(OmniModuleConfig):
    default = True
    name = "addons.studio_portal"
    label = "omni_studio_portal"
    verbose_name = "Objets Studio au portail"

    def ready(self):
        super().ready()
        from . import services
        services.register()
