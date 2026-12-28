from omni.apps import OmniModuleConfig


class OhsLockoutConfig(OmniModuleConfig):
    default = True
    name = "addons.ohs_lockout"
    label = "omni_ohs_lockout"
    verbose_name = "Lockout / tagout"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
