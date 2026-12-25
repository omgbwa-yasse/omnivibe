from omni.apps import OmniModuleConfig


class TasksConfig(OmniModuleConfig):
    default = True
    name = "modules.tasks"
    label = "omni_tasks"
    verbose_name = "Tasks"

    def ready(self):
        super().ready()
        from .ai_tools import register_tools
        register_tools()  # AI tools (module 8)
        from omni.imports import register as register_import

        from .importer import IMPORTER
        register_import(IMPORTER)  # import assistant (module 123)
        from omni.search import register

        from .search import provider
        register("tasks", provider)  # global search (module 122)
