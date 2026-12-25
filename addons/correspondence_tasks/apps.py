from omni.apps import OmniModuleConfig


class CorrespondenceTasksConfig(OmniModuleConfig):
    default = True
    name = "addons.correspondence_tasks"
    label = "omni_correspondence_tasks"
    verbose_name = "Processing tasks"

    def ready(self):
        super().ready()
        from .handlers import register  # subscribe to the parent module's events
        register()
