from omni.apps import OmniModuleConfig


class AppointmentsBookingPageConfig(OmniModuleConfig):
    default = True
    name = "addons.appointments_booking_page"
    label = "omni_appointments_booking_page"
    verbose_name = "Online booking page"

    def ready(self):
        super().ready()
        from .services import register
        register()
