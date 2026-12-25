from omni.apps import OmniModuleConfig


class AttendanceConfig(OmniModuleConfig):
    default = True
    name = "modules.attendance"
    label = "omni_attendance"
    verbose_name = "Attendance and leave"

    def ready(self):
        super().ready()
        from . import guards, settings  # noqa: F401 — usage locks and configuration checks
        guards.connect()                # T6
        from .services.handlers import subscribe
        subscribe()                     # F22: events of module 31
