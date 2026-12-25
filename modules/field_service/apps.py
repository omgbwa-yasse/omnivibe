from omni.apps import OmniModuleConfig


class FieldServiceConfig(OmniModuleConfig):
    default = True
    name = "modules.field_service"
    label = "omni_field_service"
    verbose_name = "Field service"

    def ready(self):
        super().ready()
        from omni.search import register

        from . import settings as _settings  # noqa: F401 — usage lock and checks C01–C04
        from .indicators import install as install_indicators
        from .search import provider
        register("field_service", provider)  # global search (module 122)
        install_indicators()  # dashboards (module 37)
        from omni.events import bus

        from .events import CLOSED
        from .services.addons import on_closed
        bus.subscribe(CLOSED, on_closed)  # add-ons field_service_stock (P07) and field_service_billing (P08)
