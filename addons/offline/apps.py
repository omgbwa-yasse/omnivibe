from omni.apps import OmniModuleConfig


class OfflineConfig(OmniModuleConfig):
    default = True
    name = "addons.offline"
    label = "omni_offline"
    verbose_name = "Offline mode"
