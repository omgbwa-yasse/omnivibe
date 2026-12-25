from omni.apps import OmniModuleConfig


class WorkflowsSignConfig(OmniModuleConfig):
    default = True
    name = "addons.workflows_sign"
    label = "omni_workflows_sign"
    verbose_name = "Electronic signature in workflows"

    def ready(self):
        super().ready()
        from addons.documents_sign.services import register_source
        from omni.events import bus

        from . import services as s

        register_source("workflows.", s.on_done)
        bus.subscribe("workflows.step.activated", s.on_step)
