from omni.apps import OmniModuleConfig


class PayrollConfig(OmniModuleConfig):
    default = True
    name = "modules.payroll"
    label = "omni_payroll"
    verbose_name = "Payroll"

    def ready(self):
        super().ready()
        from . import guards, settings  # noqa: F401 — configuration checks
        guards.connect()                # T6, RG13
        from .services.handlers import subscribe
        subscribe()                     # F15: exits confirmed in module 31
