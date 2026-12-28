from omni.apps import OmniModuleConfig


class AiRagConfig(OmniModuleConfig):
    default = True
    name = "addons.ai_rag"
    label = "omni_ai_rag"
    verbose_name = "Réponses sourcées"

    def ready(self):
        super().ready()
        from . import services
        services.register()
