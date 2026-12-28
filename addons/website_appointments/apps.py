from omni.apps import OmniModuleConfig


class WebsiteAppointmentsConfig(OmniModuleConfig):
    default = True
    name = "addons.website_appointments"
    label = "omni_website_appointments"
    verbose_name = "Rendez-vous en ligne"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401
