from omni.apps import OmniModuleConfig


class TrainingElearningConfig(OmniModuleConfig):
    default = True
    name = "addons.training_elearning"
    label = "omni_training_elearning"
    verbose_name = "E-learning for training"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from omni.events import bus

        from . import services

        bus.subscribe("elearning.course_completed", services.on_completed)
