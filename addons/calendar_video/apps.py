from omni.apps import OmniModuleConfig


class CalendarVideoConfig(OmniModuleConfig):
    default = True
    name = "addons.calendar_video"
    label = "omni_calendar_video"
    verbose_name = "Video meetings"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from omni.events import bus

        from . import services

        bus.subscribe("calendar.event_created", services.on_event_created)
