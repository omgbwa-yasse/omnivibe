from omni.apps import OmniModuleConfig


class AccountingConfig(OmniModuleConfig):
    default = True
    name = "modules.accounting"
    label = "omni_accounting"
    verbose_name = "Multi-GAAP accounting"

    def ready(self):
        super().ready()
        from . import settings  # noqa: F401 — usage lock and configuration checks
