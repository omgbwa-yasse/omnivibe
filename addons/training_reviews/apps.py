from omni.apps import OmniModuleConfig


class TrainingReviewsConfig(OmniModuleConfig):
    default = True
    name = "addons.training_reviews"
    label = "omni_training_reviews"
    verbose_name = "Delayed training review"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from omni.events import bus

        from . import services

        bus.subscribe("training.session_closed", services.on_session_closed)
