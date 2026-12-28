from omni.apps import OmniModuleConfig


class ProjectsClientPortalConfig(OmniModuleConfig):
    default = True
    name = "addons.projects_client_portal"
    label = "omni_projects_client_portal"
    verbose_name = "Project client portal"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from . import services
        services.register()
