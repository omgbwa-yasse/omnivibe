from omni.apps import OmniModuleConfig


class ShiftsConfig(OmniModuleConfig):
    default = True
    name = "modules.shifts"
    label = "omni_shifts"
    verbose_name = "Shift planning"

    def ready(self):
        super().ready()
        from . import guards, settings  # noqa: F401 — configuration checks
        guards.connect()                # T6
        from .services.handlers import subscribe
        subscribe()                     # F16: events of module 31
