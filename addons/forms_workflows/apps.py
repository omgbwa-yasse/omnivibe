from omni.apps import OmniModuleConfig


class FormsWorkflowsConfig(OmniModuleConfig):
    default = True
    name = "addons.forms_workflows"
    label = "omni_forms_workflows"
    verbose_name = "Réponses vers Workflows"

    def ready(self):
        super().ready()
        from .handlers import register

        register()
