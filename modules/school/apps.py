from omni.apps import OmniModuleConfig


class SchoolConfig(OmniModuleConfig):
    default = True
    name = "modules.school"
    label = "omni_school"
    verbose_name = "School"

    def ready(self):
        super().ready()
        from . import dashboard  # noqa: F401 — indicators of /apps/school
