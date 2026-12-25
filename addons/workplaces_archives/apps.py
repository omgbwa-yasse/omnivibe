from omni.apps import OmniModuleConfig


class WorkplacesArchivesConfig(OmniModuleConfig):
    default = True
    name = "addons.workplaces_archives"
    label = "omni_workplaces_archives"
    verbose_name = "Filing of workspace documents"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services

        bus.subscribe("workplaces.workplace.archived", services.on_workplace_archived)
