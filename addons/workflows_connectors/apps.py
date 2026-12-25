from omni.apps import OmniModuleConfig


class WorkflowsConnectorsConfig(OmniModuleConfig):
    default = True
    name = "addons.workflows_connectors"
    label = "omni_workflows_connectors"
    verbose_name = "Workflow connectors"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services
        services.register()
        bus.subscribe_all(services.on_event)
