from omni.apps import OmniModuleConfig


class ImportSageConfig(OmniModuleConfig):
    default = True
    name = "addons.import_sage"
    label = "omni_import_sage"
    verbose_name = "Import depuis Sage"

    def ready(self):
        super().ready()
        from . import services
        services.register()
