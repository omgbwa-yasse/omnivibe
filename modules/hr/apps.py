from omni.apps import OmniModuleConfig


class HrConfig(OmniModuleConfig):
    default = True
    name = "modules.hr"
    label = "omni_hr"
    verbose_name = "HR records"

    def ready(self):
        super().ready()
        from . import guards, settings  # noqa: F401 — usage locks and configuration checks
        guards.connect()                # T6: deletion guards on every path
        from .ai_tools import register_tools
        register_tools()                # module 8
        from omni.imports import register as register_import

        from .importer import IMPORTER
        register_import(IMPORTER)       # module 123
        from omni.search import register

        from .search import provider
        register("hr", provider)        # module 122
        from .templates_def import define_templates
        define_templates()              # module 121
        from omni.events import bus

        from .services.career import on_recruitment_hired
        bus.subscribe("recruitment.hired", on_recruitment_hired)   # module 34, when installed
