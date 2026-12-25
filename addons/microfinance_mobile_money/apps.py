from omni.apps import OmniModuleConfig


class MicrofinanceMobileMoneyConfig(OmniModuleConfig):
    default = True
    name = "addons.microfinance_mobile_money"
    label = "omni_microfinance_mobile_money"
    verbose_name = "Microfinance repayments by mobile money"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services
        bus.subscribe("payments.payment.confirmed", services.on_payment_confirmed)
