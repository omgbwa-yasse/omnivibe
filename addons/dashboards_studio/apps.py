from omni.apps import OmniModuleConfig


class DashboardsStudioConfig(OmniModuleConfig):
    default = True
    name = "addons.dashboards_studio"
    label = "omni_dashboards_studio"
    verbose_name = "Studio de tableaux de bord"

    def ready(self):
        super().ready()
        from . import services
        services.register()
