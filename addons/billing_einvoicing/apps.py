from omni.apps import OmniModuleConfig


class BillingEinvoicingConfig(OmniModuleConfig):
    default = True
    name = "addons.billing_einvoicing"
    label = "omni_billing_einvoicing"
    verbose_name = "E-invoicing of subscriptions"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from omni.events import bus

        from . import services

        bus.subscribe("billing.invoice_issued", services.on_issued)
