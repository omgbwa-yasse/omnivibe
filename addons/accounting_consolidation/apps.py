from omni.apps import OmniModuleConfig


class AccountingConsolidationConfig(OmniModuleConfig):
    default = True
    name = "addons.accounting_consolidation"
    label = "omni_accounting_consolidation"
    verbose_name = "Group consolidation"

    def ready(self):
        super().ready()
        from omni.sector_i18n import FR

        from .i18n import FR as OWN

        FR.update({k: v for k, v in OWN.items() if k not in FR})
