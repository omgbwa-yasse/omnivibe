from omni.apps import OmniModuleConfig


class AiA2aConfig(OmniModuleConfig):
    default = True
    name = "addons.ai_a2a"
    label = "omni_ai_a2a"
    verbose_name = "Délégation entre agents"

    def ready(self):
        super().ready()
        from . import services
        services.register()
