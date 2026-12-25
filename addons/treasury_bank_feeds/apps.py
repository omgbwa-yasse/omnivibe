from omni.apps import OmniModuleConfig


class TreasuryBankFeedsConfig(OmniModuleConfig):
    default = True
    name = "addons.treasury_bank_feeds"
    label = "omni_treasury_bank_feeds"
    verbose_name = "Bank feeds"

    def ready(self):
        super().ready()
        from .services import register
        register()
