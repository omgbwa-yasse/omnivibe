from omni.apps import OmniModuleConfig


class ArchivesStorageGdriveConfig(OmniModuleConfig):
    default = True
    name = "addons.archives_storage_gdrive"
    label = "omni_archives_storage_gdrive"
    verbose_name = "Google Drive (shared drive)"

    def ready(self):
        super().ready()
        from modules.archives.storage import register

        from .provider import GoogleDriveProvider
        register(GoogleDriveProvider)  # extension point `storage_providers` of module 14
