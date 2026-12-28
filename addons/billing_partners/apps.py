from omni.apps import OmniModuleConfig


class BillingPartnersConfig(OmniModuleConfig):
    default = True
    name = "addons.billing_partners"
    label = "omni_billing_partners"
    verbose_name = "Reseller partners"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from omni.events import bus

        from . import services

        bus.subscribe("billing.invoice_paid", services.on_paid)
