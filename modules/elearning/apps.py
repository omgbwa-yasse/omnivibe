from omni.apps import OmniModuleConfig


class ElearningConfig(OmniModuleConfig):
    default = True
    name = "modules.elearning"
    label = "omni_elearning"
    verbose_name = "E-learning"

    def ready(self):
        super().ready()
        from . import dashboard  # noqa: F401 — indicators of /apps/elearning
