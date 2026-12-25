from omni.apps import OmniModuleConfig


class TreasuryAccountingLinkConfig(OmniModuleConfig):
    default = True
    name = "addons.treasury_accounting_link"
    label = "omni_treasury_accounting_link"
    verbose_name = "Accounting link"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import handlers
        bus.subscribe("cash_movement.recorded", handlers.on_recorded)
        bus.subscribe("cash_movement.cancelled", handlers.on_cancelled)
