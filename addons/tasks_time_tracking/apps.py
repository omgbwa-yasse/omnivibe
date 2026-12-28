from omni.apps import OmniModuleConfig


class TasksTimeTrackingConfig(OmniModuleConfig):
    default = True
    name = "addons.tasks_time_tracking"
    label = "omni_tasks_time_tracking"
    verbose_name = "Time tracking"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from omni.events import bus

        from . import services

        bus.subscribe("task.completed", services.on_task_closed)
        bus.subscribe("task.cancelled", services.on_task_closed)
