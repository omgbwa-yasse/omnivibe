from omni.apps import OmniModuleConfig


class AccountingPayrollConfig(OmniModuleConfig):
    default = True
    name = "addons.accounting_payroll"
    label = "omni_accounting_payroll"
    verbose_name = "Payroll entries in the accounts"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services

        bus.subscribe("payroll.closed", services.on_closed)
