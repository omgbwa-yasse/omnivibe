from omni.apps import OmniModuleConfig


class RecruitmentConfig(OmniModuleConfig):
    default = True
    name = "modules.recruitment"
    label = "omni_recruitment"
    verbose_name = "Recruitment"

    def ready(self):
        super().ready()
        from . import guards, settings  # noqa: F401 — configuration checks
        guards.connect()                # T6
