from omni.apps import OmniModuleConfig


class PassengerOnlineTicketsConfig(OmniModuleConfig):
    default = True
    name = "addons.passenger_online_tickets"
    label = "omni_passenger_online_tickets"
    verbose_name = "Online bus tickets"

    def ready(self):
        super().ready()
        from .services import register
        register()
