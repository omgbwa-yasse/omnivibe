from omni.apps import OmniModuleConfig


class PaymentsCardConfig(OmniModuleConfig):
    default = True
    name = "addons.payments_card"
    label = "omni_payments_card"
    verbose_name = "Card payments"

    def ready(self):
        super().ready()
        from .services import register
        register()
