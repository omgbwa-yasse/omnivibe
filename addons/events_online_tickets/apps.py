from omni.apps import OmniModuleConfig


class EventsOnlineTicketsConfig(OmniModuleConfig):
    default = True
    name = "addons.events_online_tickets"
    label = "omni_events_online_tickets"
    verbose_name = "Online ticketing"

    def ready(self):
        super().ready()
        from .services import register
        register()
