from omni.apps import OmniModuleConfig


class PaymentsLinksConfig(OmniModuleConfig):
    default = True
    name = "addons.payments_links"
    label = "omni_payments_links"
    verbose_name = "Payment links by SMS, WhatsApp and email"
