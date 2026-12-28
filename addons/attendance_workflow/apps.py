from omni.apps import OmniModuleConfig


class AttendanceWorkflowConfig(OmniModuleConfig):
    default = True
    name = "addons.attendance_workflow"
    label = "omni_attendance_workflow"
    verbose_name = "Extra leave approval"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from omni.events import bus

        from . import services

        services.connect()
        bus.subscribe("attendance.leave_requested", services.on_requested)
        bus.subscribe("attendance.leave_rejected", services.close_on_end)
        bus.subscribe("attendance.leave_cancelled", services.close_on_end)
