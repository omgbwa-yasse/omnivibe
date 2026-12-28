from omni.apps import OmniModuleConfig


class QualityDocumentsConfig(OmniModuleConfig):
    default = True
    name = "addons.quality_documents"
    label = "omni_quality_documents"
    verbose_name = "Document control"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
