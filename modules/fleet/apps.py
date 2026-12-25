from omni.apps import OmniModuleConfig


class FleetConfig(OmniModuleConfig):
    default = True
    name = "modules.fleet"
    label = "omni_fleet"
    verbose_name = "Deliveries and fleet"

    def ready(self):
        super().ready()
        from omni.search import register

        from . import settings as _settings  # noqa: F401 — usage lock and checks C01–C04
        from .indicators import install as install_indicators
        from .search import provider
        register("fleet", provider)  # global search (module 122)
        install_indicators()  # dashboards (module 37)
        from omni.events import bus

        from .events import DELIVERY_DELIVERED
        from .services.addons import on_delivered
        bus.subscribe(DELIVERY_DELIVERED, on_delivered)  # add-on fleet_billing (P12 = each)
