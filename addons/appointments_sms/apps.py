from omni.apps import OmniModuleConfig


class AppointmentsSmsConfig(OmniModuleConfig):
    default = True
    name = "addons.appointments_sms"
    label = "omni_appointments_sms"
    verbose_name = "Appointment SMS and WhatsApp reminders"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services
        bus.subscribe("appointment.booked", services.on_booked)
        bus.subscribe("appointment.cancelled", services.on_cancelled)
