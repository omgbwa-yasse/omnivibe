from omni.apps import OmniModuleConfig


class AccountingSalesPurchasesConfig(OmniModuleConfig):
    default = True
    name = "addons.accounting_sales_purchases"
    label = "omni_accounting_sales_purchases"
    verbose_name = "Sales and purchases accounting"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services
        for event in ("invoice.posted", "credit_note.posted", "invoice.cancelled", "purchase.received"):
            bus.subscribe(event, services.on_event)
