from omni.apps import OmniModuleConfig


class PosOfflineConfig(OmniModuleConfig):
    default = True
    name = "addons.pos_offline"
    label = "omni_pos_offline"
    verbose_name = "Offline point of sale"

    def ready(self):
        super().ready()
        from .services import register
        register()
