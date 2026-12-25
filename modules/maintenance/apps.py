from omni.apps import OmniModuleConfig


class MaintenanceConfig(OmniModuleConfig):
    default = True
    name = "modules.maintenance"
    label = "omni_maintenance"
    verbose_name = "Maintenance"

    def ready(self):
        super().ready()
        from omni.search import register

        from . import settings as _settings  # noqa: F401 — usage locks and checks C01–C04
        from .search import provider
        register("maintenance", provider)  # global search (module 122)
        from .indicators import install as install_indicators
        install_indicators()  # dashboards (module 37)
        from omni.imports import register as register_import

        from .ai_tools import register_tools
        from .importer import IMPORTER
        register_tools()                 # module 8
        register_import(IMPORTER)        # module 123
