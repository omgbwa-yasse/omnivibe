from omni.apps import OmniModuleConfig


class BudgetsConfig(OmniModuleConfig):
    default = True
    name = "modules.budgets"
    label = "omni_budgets"
    verbose_name = "Budgets"

    def ready(self):
        super().ready()
        from . import settings  # noqa: F401 — configuration checks
