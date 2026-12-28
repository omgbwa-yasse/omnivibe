from omni.apps import OmniModuleConfig


class WebsiteEventsConfig(OmniModuleConfig):
    default = True
    name = "addons.website_events"
    label = "omni_website_events"
    verbose_name = "Événements en ligne"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401
