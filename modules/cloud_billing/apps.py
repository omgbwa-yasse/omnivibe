from omni.apps import OmniModuleConfig


class CloudBillingConfig(OmniModuleConfig):
    default = True
    name = "modules.cloud_billing"
    label = "omni_cloud_billing"
    verbose_name = "Omni Cloud billing"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import (
            gateways,  # noqa: F401 — built-in payment gateways
            settings,  # noqa: F401 — checks C01–C02
        )
        from .services import on_ai_usage
        bus.subscribe("ai.usage_recorded", on_ai_usage)    # AI tokens → usage of the organisation
