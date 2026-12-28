from omni.apps import OmniModuleConfig


class AccountingEinvoiceArchiveConfig(OmniModuleConfig):
    default = True
    name = "addons.accounting_einvoice_archive"
    label = "omni_accounting_einvoice_archive"
    verbose_name = "Invoice archive"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
        from omni.events import bus

        from . import services

        bus.subscribe("invoice.posted", services.on_posted)
        bus.subscribe("credit_note.posted", services.on_posted)
