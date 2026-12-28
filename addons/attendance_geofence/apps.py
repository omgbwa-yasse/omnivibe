from omni.apps import OmniModuleConfig


class AttendanceGeofenceConfig(OmniModuleConfig):
    default = True
    name = "addons.attendance_geofence"
    label = "omni_attendance_geofence"
    verbose_name = "Geofenced mobile punch"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
