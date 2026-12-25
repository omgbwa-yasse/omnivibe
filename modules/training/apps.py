from omni.apps import OmniModuleConfig


class TrainingConfig(OmniModuleConfig):
    default = True
    name = "modules.training"
    label = "omni_training"
    verbose_name = "Training"

    def ready(self):
        super().ready()
        from . import guards, settings  # noqa: F401 — configuration checks
        guards.connect()                # T6, RG14
        from .services.handlers import subscribe
        subscribe()                     # RG17: exits confirmed in module 31
