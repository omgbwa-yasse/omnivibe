from omni.apps import OmniModuleConfig


class EvidentialArchivingConfig(OmniModuleConfig):
    default = True
    name = "addons.evidential_archiving"
    label = "omni_evidential_archiving"
    verbose_name = "Archivage probant"

    def ready(self):
        super().ready()
        from omni.events import bus

        from . import services

        bus.subscribe("document.filed", services.on_document)
        bus.subscribe("document.versioned", services.on_document)
