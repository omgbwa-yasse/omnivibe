from omni.apps import OmniModuleConfig


class BudgetsProjectsConfig(OmniModuleConfig):
    default = True
    name = "addons.budgets_projects"
    label = "omni_budgets_projects"
    verbose_name = "Project budgets"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from . import services  # noqa: F401 — signal receivers
