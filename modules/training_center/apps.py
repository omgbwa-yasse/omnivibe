from omni.apps import OmniModuleConfig


class TrainingCenterConfig(OmniModuleConfig):
    default = True
    name = "modules.training_center"
    label = "omni_training_center"
    verbose_name = "Training center"

    def ready(self):
        super().ready()
        from . import dashboard  # noqa: F401 — indicators of /apps/training_center
