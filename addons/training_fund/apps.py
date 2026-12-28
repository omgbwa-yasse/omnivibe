from omni.apps import OmniModuleConfig


class TrainingFundConfig(OmniModuleConfig):
    default = True
    name = "addons.training_fund"
    label = "omni_training_fund"
    verbose_name = "Training funding"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
