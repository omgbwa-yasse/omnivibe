from omni.apps import OmniModuleConfig


class AccountingIfrsLedgerConfig(OmniModuleConfig):
    default = True
    name = "addons.accounting_ifrs_ledger"
    label = "omni_accounting_ifrs_ledger"
    verbose_name = "IFRS restatement"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
