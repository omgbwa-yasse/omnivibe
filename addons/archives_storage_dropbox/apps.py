from omni.apps import OmniModuleConfig


class ArchivesStorageDropboxConfig(OmniModuleConfig):
    default = True
    name = "addons.archives_storage_dropbox"
    label = "omni_archives_storage_dropbox"
    verbose_name = "Dropbox"

    def ready(self):
        super().ready()
        from modules.archives.storage import register

        from .provider import DropboxProvider
        register(DropboxProvider)  # extension point `storage_providers` of module 14
