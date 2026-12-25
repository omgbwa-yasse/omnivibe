from omni.apps import OmniModuleConfig


class DataImportConfig(OmniModuleConfig):
    default = True
    name = "modules.data_import"
    label = "omni_data_import"
    verbose_name = "Import and migration"
