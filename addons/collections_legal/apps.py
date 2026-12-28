from omni.apps import OmniModuleConfig


class CollectionsLegalConfig(OmniModuleConfig):
    default = True
    name = "addons.collections_legal"
    label = "omni_collections_legal"
    verbose_name = "Legal recovery"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from omni.events import bus

        from . import services

        bus.subscribe("collections.case_escalated", services.on_escalated)
