from omni.apps import OmniModuleConfig


class CalendarRoomsConfig(OmniModuleConfig):
    default = True
    name = "addons.calendar_rooms"
    label = "omni_calendar_rooms"
    verbose_name = "Rooms and equipment"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from omni.events import bus

        from . import services

        bus.subscribe("calendar.event_cancelled", services.on_event_cancelled)
        bus.subscribe("calendar.event_updated", services.on_event_updated)
