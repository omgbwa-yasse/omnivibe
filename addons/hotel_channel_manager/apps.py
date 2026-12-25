from omni.apps import OmniModuleConfig


class HotelChannelManagerConfig(OmniModuleConfig):
    default = True
    name = "addons.hotel_channel_manager"
    label = "omni_hotel_channel_manager"
    verbose_name = "Hotel channel manager"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services
        services.register()
        for ev in ("hotel.reserved", "hotel.cancelled", "hotel.checked_out", "hotel.checked_in"):
            bus.subscribe(ev, services.on_hotel_change)
