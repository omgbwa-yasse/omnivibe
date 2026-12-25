from omni.apps import OmniModuleConfig


class BackupsConfig(OmniModuleConfig):
    default = True
    name = "modules.backups"
    label = "omni_backups"
    verbose_name = "Backups per app"
