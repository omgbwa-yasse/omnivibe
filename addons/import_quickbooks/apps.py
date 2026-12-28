from omni.apps import OmniModuleConfig


class ImportQuickbooksConfig(OmniModuleConfig):
    default = True
    name = "addons.import_quickbooks"
    label = "omni_import_quickbooks"
    verbose_name = "Import depuis QuickBooks"

    def ready(self):
        super().ready()
        from . import services
        services.register()
