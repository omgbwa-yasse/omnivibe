from omni.apps import OmniModuleConfig


class UniversityConfig(OmniModuleConfig):
    default = True
    name = "modules.university"
    label = "omni_university"
    verbose_name = "University"

    def ready(self):
        super().ready()
        from . import dashboard  # noqa: F401 — indicators of /apps/university
