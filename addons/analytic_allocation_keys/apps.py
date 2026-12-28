from omni.apps import OmniModuleConfig


class AnalyticAllocationKeysConfig(OmniModuleConfig):
    default = True
    name = "addons.analytic_allocation_keys"
    label = "omni_analytic_allocation_keys"
    verbose_name = "Allocation keys"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from . import services  # noqa: F401 — signal receivers
