from omni.apps import OmniModuleConfig


class HospitalAppointmentsConfig(OmniModuleConfig):
    default = True
    name = "addons.hospital_appointments"
    label = "omni_hospital_appointments"
    verbose_name = "Hospital consultations from appointments"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services

        bus.subscribe("hospital.encounter.closed", services.on_encounter_closed)
