from omni.apps import OmniModuleConfig


class HelpdeskDiscoveryConfig(OmniModuleConfig):
    default = True
    name = "addons.helpdesk_discovery"
    label = "omni_helpdesk_discovery"
    verbose_name = "Network discovery"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
