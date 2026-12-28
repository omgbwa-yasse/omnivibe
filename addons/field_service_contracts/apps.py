from omni.apps import OmniModuleConfig


class FieldServiceContractsConfig(OmniModuleConfig):
    default = True
    name = "addons.field_service_contracts"
    label = "omni_field_service_contracts"
    verbose_name = "Service contracts"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from omni.events import bus

        from . import services

        bus.subscribe("field_service.intervention_requested", services.on_requested)
        bus.subscribe("field_service.intervention_closed", services.on_closed)
