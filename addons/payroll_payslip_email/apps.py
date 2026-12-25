from omni.apps import OmniModuleConfig


class PayrollPayslipEmailConfig(OmniModuleConfig):
    default = True
    name = "addons.payroll_payslip_email"
    label = "omni_payroll_payslip_email"
    verbose_name = "Payslips by email"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services as s

        bus.subscribe("payroll.closed", s.on_closed)
