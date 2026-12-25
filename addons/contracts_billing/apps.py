from omni.apps import OmniModuleConfig


class ContractsBillingConfig(OmniModuleConfig):
    default = True
    name = "addons.contracts_billing"
    label = "omni_contracts_billing"
    verbose_name = "Billing schedule of contracts"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services as s

        bus.subscribe("contract.signed", s.on_signed)
        bus.subscribe("contract.renewed", s.on_signed)
        bus.subscribe("contract.terminated", s.on_terminated)
