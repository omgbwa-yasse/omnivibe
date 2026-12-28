from omni.apps import OmniModuleConfig


class FleetOptimizerConfig(OmniModuleConfig):
    default = True
    name = "addons.fleet_optimizer"
    label = "omni_fleet_optimizer"
    verbose_name = "Round optimizer"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
