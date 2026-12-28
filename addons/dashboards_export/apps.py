from omni.apps import OmniModuleConfig


class DashboardsExportConfig(OmniModuleConfig):
    default = True
    name = "addons.dashboards_export"
    label = "omni_dashboards_export"
    verbose_name = "Export des tableaux de bord"

    def ready(self):
        super().ready()
        from . import services
        services.register()
