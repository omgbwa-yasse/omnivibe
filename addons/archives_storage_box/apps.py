from omni.apps import OmniModuleConfig


class ArchivesStorageBoxConfig(OmniModuleConfig):
    default = True
    name = "addons.archives_storage_box"
    label = "omni_archives_storage_box"
    verbose_name = "Box"

    def ready(self):
        super().ready()
        from modules.archives.storage import register

        from .provider import BoxProvider
        register(BoxProvider)  # extension point `storage_providers` of module 14
