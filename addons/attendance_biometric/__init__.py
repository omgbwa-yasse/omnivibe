"""Add-on attendance_biometric — badge, fingerprint and face terminals feed the punches of module 33.

- ZKTeco and compatible terminals push their logs over the ADMS / « iclock » protocol (serial number known).
- Hikvision face terminals send their access events (ISAPI event push) to a private address.
- Any terminal's export file (attlog.dat, TXT or CSV: badge, date and time) can be imported from the screen.
- The badge number is linked to the employee (`BadgeLink`, or the employee number). Each log becomes a punch with
  source « device » through the module's own rules (contract in force, open period, duplicates); every log is
  kept with its outcome, so a refused badge stays visible.
"""
from omni.apps import OmniModuleConfig


class AttendanceBiometricConfig(OmniModuleConfig):
    default = True
    name = "addons.attendance_biometric"
    label = "omni_attendance_biometric"
    verbose_name = "Attendance terminals"

    def ready(self):
        super().ready()
        from . import services
        services.register()
