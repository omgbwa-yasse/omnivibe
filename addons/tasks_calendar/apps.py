from omni.apps import OmniModuleConfig

EVENTS = (
    "task.created",
    "task.assigned",
    "task.updated",
    "task.started",
    "task.completed",
    "task.cancelled",
    "task.reopened",
)


class TasksCalendarConfig(OmniModuleConfig):
    default = True
    name = "addons.tasks_calendar"
    label = "omni_tasks_calendar"
    verbose_name = "Task due dates in the calendar"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services as s

        for e in EVENTS:
            bus.subscribe(e, s.on_task)
