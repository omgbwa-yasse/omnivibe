from omni.apps import OmniModuleConfig


class DashboardsConfig(OmniModuleConfig):
    default = True
    name = "modules.dashboards"
    label = "omni_dashboards"
    verbose_name = "Dashboards"

    def ready(self):
        super().ready()
        from . import settings as _settings  # noqa: F401 — checks C01, C02
