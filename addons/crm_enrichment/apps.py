from omni.apps import OmniModuleConfig


class CrmEnrichmentConfig(OmniModuleConfig):
    default = True
    name = "addons.crm_enrichment"
    label = "omni_crm_enrichment"
    verbose_name = "Lead enrichment"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from . import services  # noqa: F401 — signals
