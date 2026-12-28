from omni.apps import OmniModuleConfig


class ContactsEnrichmentConfig(OmniModuleConfig):
    default = True
    name = "addons.contacts_enrichment"
    label = "omni_contacts_enrichment"
    verbose_name = "Contact enrichment"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from . import services  # noqa: F401 — signals
