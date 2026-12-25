from omni.apps import OmniModuleConfig


class ProjectsConfig(OmniModuleConfig):
    default = True
    name = "modules.projects"
    label = "omni_projects"
    verbose_name = "Projects"

    def ready(self):
        super().ready()
        from . import settings  # noqa: F401 — configuration check C01
