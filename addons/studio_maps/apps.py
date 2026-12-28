from omni.apps import OmniModuleConfig


class StudioMapsConfig(OmniModuleConfig):
    default = True
    name = "addons.studio_maps"
    label = "omni_studio_maps"
    verbose_name = "Carte des objets Studio"

    def ready(self):
        super().ready()
        from . import services
        services.register()
