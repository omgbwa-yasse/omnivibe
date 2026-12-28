from omni.apps import OmniModuleConfig


class PayrollLoansConfig(OmniModuleConfig):
    default = True
    name = "addons.payroll_loans"
    label = "omni_payroll_loans"
    verbose_name = "Loans and salary advances"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from omni.events import bus

        from . import services

        bus.subscribe("payroll.closed", services.on_closed)
